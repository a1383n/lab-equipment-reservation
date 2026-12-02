from contextlib import contextmanager
from pathlib import Path
import sqlite3

from .models import Equipment, Reservation


@contextmanager
def connect(database):
    connection = sqlite3.connect(database)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            yield connection
    finally:
        connection.close()


def initialize(database):
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    with connect(database) as connection:
        connection.executescript(schema)


class ReservationRepository:
    def __init__(self, connection):
        self.connection = connection

    def list_equipment(self):
        rows = self.connection.execute("SELECT id, name FROM equipment ORDER BY id")
        return [Equipment(**row) for row in rows]

    def equipment_exists(self, equipment_id):
        return self.connection.execute(
            "SELECT 1 FROM equipment WHERE id = ?", (equipment_id,)
        ).fetchone() is not None

    def overlaps(self, equipment_id, start, end):
        return self.connection.execute(
            """SELECT 1 FROM reservation
               WHERE equipment_id = ? AND status = 'confirmed'
                 AND starts_at < ? AND ends_at > ? LIMIT 1""",
            (equipment_id, end, start),
        ).fetchone() is not None

    def insert(self, equipment_id, owner, start, end):
        cursor = self.connection.execute(
            """INSERT INTO reservation (equipment_id, owner, starts_at, ends_at, status)
               VALUES (?, ?, ?, ?, 'confirmed')""",
            (equipment_id, owner, start, end),
        )
        return Reservation(cursor.lastrowid, equipment_id, owner, start, end, "confirmed")

    def get_for_owner(self, reservation_id, owner):
        row = self.connection.execute(
            "SELECT * FROM reservation WHERE id = ? AND owner = ?",
            (reservation_id, owner),
        ).fetchone()
        return Reservation(**row) if row else None

    def list_for_owner(self, owner):
        rows = self.connection.execute(
            "SELECT * FROM reservation WHERE owner = ? ORDER BY starts_at, id",
            (owner,),
        )
        return [Reservation(**row) for row in rows]

    def cancel(self, reservation_id):
        self.connection.execute(
            "UPDATE reservation SET status = 'cancelled' WHERE id = ?", (reservation_id,)
        )
