-- 仅供 B 的独立连接测试；全站初始化由 C 维护。
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('ADMIN', 'STUDENT'))
);
CREATE TABLE equipment (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL
);
CREATE TABLE slots (
    id INTEGER PRIMARY KEY,
    equipment_id INTEGER NOT NULL REFERENCES equipment(id),
    starts_at INTEGER NOT NULL,
    ends_at INTEGER NOT NULL CHECK (ends_at > starts_at),
    status TEXT NOT NULL CHECK (status IN ('OPEN', 'CLOSED')),
    created_at INTEGER NOT NULL
);
CREATE TABLE bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_id INTEGER NOT NULL REFERENCES slots(id),
    student_id INTEGER NOT NULL REFERENCES users(id),
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'APPROVED', 'CANCELLED', 'REJECTED')),
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    updated_by_user_id INTEGER NOT NULL REFERENCES users(id)
);
CREATE UNIQUE INDEX ux_bookings_active_slot ON bookings(slot_id)
WHERE status IN ('PENDING', 'APPROVED');
