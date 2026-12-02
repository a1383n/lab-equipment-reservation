from dataclasses import dataclass


@dataclass(frozen=True)
class Equipment:
    id: int
    name: str


@dataclass(frozen=True)
class Reservation:
    id: int
    equipment_id: int
    owner: str
    starts_at: str
    ends_at: str
    status: str
