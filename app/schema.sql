CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('ADMIN', 'STUDENT'))
);

CREATE TABLE IF NOT EXISTS equipment (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS slots (
    id INTEGER PRIMARY KEY,
    equipment_id INTEGER NOT NULL REFERENCES equipment(id),
    starts_at INTEGER NOT NULL CHECK (typeof(starts_at) = 'integer'),
    ends_at INTEGER NOT NULL CHECK (typeof(ends_at) = 'integer' AND ends_at > starts_at),
    status TEXT NOT NULL CHECK (status IN ('OPEN', 'CLOSED')),
    created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_slots_equipment_start ON slots(equipment_id, starts_at);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_id INTEGER NOT NULL REFERENCES slots(id),
    student_id INTEGER NOT NULL REFERENCES users(id),
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'APPROVED', 'CANCELLED', 'REJECTED')),
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    updated_by_user_id INTEGER NOT NULL REFERENCES users(id)
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_bookings_active_slot ON bookings(slot_id)
WHERE status IN ('PENDING', 'APPROVED');

CREATE INDEX IF NOT EXISTS ix_bookings_slot_status ON bookings(slot_id, status);
