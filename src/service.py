from dataclasses import replace
from datetime import datetime, timezone

from .repository import ReservationRepository, connect


class BookingError(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status = status
        self.code = code


def parse_time(value):
    if not isinstance(value, str):
        raise BookingError(400, "invalid_time")
    try:
        time = datetime.fromisoformat(value)
        if time.utcoffset() is None:
            raise ValueError
        return time.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise BookingError(400, "invalid_time") from None


class BookingService:
    def __init__(self, database):
        self.database = database

    def list_equipment(self):
        with connect(self.database) as connection:
            return ReservationRepository(connection).list_equipment()

    def list_reservations(self, owner):
        with connect(self.database) as connection:
            return ReservationRepository(connection).list_for_owner(owner)

    def book(self, owner, payload):
        if not isinstance(payload, dict):
            raise BookingError(400, "invalid_body")
        equipment_id = payload.get("equipment_id")
        if type(equipment_id) is not int or not 1 <= equipment_id < 2**63:
            raise BookingError(400, "invalid_equipment_id")
        start = parse_time(payload.get("starts_at"))
        end = parse_time(payload.get("ends_at"))

        with connect(self.database) as connection:
            connection.execute("BEGIN IMMEDIATE")
            if start <= datetime.now(timezone.utc) or end <= start:
                raise BookingError(400, "invalid_interval")
            start_text = start.isoformat(timespec="microseconds")
            end_text = end.isoformat(timespec="microseconds")
            repository = ReservationRepository(connection)
            if not repository.equipment_exists(equipment_id):
                raise BookingError(404, "equipment_not_found")
            if repository.overlaps(equipment_id, start_text, end_text):
                raise BookingError(409, "time_conflict")
            return repository.insert(equipment_id, owner, start_text, end_text)

    def cancel(self, owner, reservation_id):
        if not 1 <= reservation_id < 2**63:
            raise BookingError(404, "reservation_not_found")
        with connect(self.database) as connection:
            connection.execute("BEGIN IMMEDIATE")
            repository = ReservationRepository(connection)
            reservation = repository.get_for_owner(reservation_id, owner)
            if reservation is None:
                raise BookingError(404, "reservation_not_found")
            if reservation.status == "cancelled":
                return reservation
            if parse_time(reservation.starts_at) <= datetime.now(timezone.utc):
                raise BookingError(409, "reservation_already_started")
            repository.cancel(reservation_id)
            return replace(reservation, status="cancelled")
