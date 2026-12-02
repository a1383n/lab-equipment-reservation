CREATE TABLE IF NOT EXISTS equipment (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS reservation (
    id INTEGER PRIMARY KEY,
    equipment_id INTEGER NOT NULL REFERENCES equipment(id),
    owner TEXT NOT NULL,
    starts_at TEXT NOT NULL,
    ends_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('confirmed', 'cancelled')),
    CHECK (starts_at < ends_at)
);
CREATE INDEX IF NOT EXISTS reservation_equipment_time
    ON reservation (equipment_id, status, starts_at, ends_at);

INSERT OR IGNORE INTO equipment VALUES (1, 'Digital Oscilloscope'), (2, 'Soldering Station');
