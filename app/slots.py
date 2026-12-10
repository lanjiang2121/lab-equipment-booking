"""时段的时间规范、管理命令及查询。"""

import re
from datetime import UTC, datetime, timedelta, timezone

from booking.db import write_transaction
from booking.errors import BookingError
from booking.service import ACTIVE_PREDICATE, has_active_booking, require_role


RFC3339_SECONDS = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)
UTC_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
BEIJING = timezone(timedelta(hours=8))


def parse_slot_time(value):
    if not isinstance(value, str) or RFC3339_SECONDS.fullmatch(value) is None:
        raise BookingError("VALIDATION_ERROR")
    try:
        utc_time = datetime.fromisoformat(value.upper()).astimezone(UTC)
    except (ValueError, OverflowError) as exc:
        raise BookingError("VALIDATION_ERROR") from exc
    return (utc_time - UTC_EPOCH) // timedelta(seconds=1)


def format_utc_time(seconds):
    value = UTC_EPOCH + timedelta(seconds=seconds)
    return value.isoformat(timespec="seconds").removesuffix("+00:00") + "Z"


def display_slot_period(starts_at, ends_at):
    timestamps = (datetime.fromisoformat(starts_at), datetime.fromisoformat(ends_at))
    try:
        return tuple(
            timestamp.astimezone(BEIJING).isoformat(sep=" ", timespec="seconds")
            for timestamp in timestamps
        )
    except OverflowError:
        return starts_at, ends_at


def list_slot_schedule(db, equipment_id=None):
    filters = "" if equipment_id is None else "WHERE s.equipment_id = ?"
    parameters = () if equipment_id is None else (equipment_id,)
    rows = db.execute(
        f"""SELECT s.id, s.equipment_id, s.starts_at, s.ends_at, s.status,
                   EXISTS (SELECT 1 FROM bookings WHERE slot_id = s.id AND {ACTIVE_PREDICATE})
                       AS has_active_booking
            FROM slots AS s
            {filters}
            ORDER BY s.starts_at, s.id""",
        parameters,
    )
    return [
        dict(
            row,
            starts_at=format_utc_time(row["starts_at"]),
            ends_at=format_utc_time(row["ends_at"]),
            has_active_booking=bool(row["has_active_booking"]),
        )
        for row in rows
    ]


def open_slot(db, actor, equipment_id, starts_at, ends_at):
    if ends_at <= starts_at:
        raise BookingError("VALIDATION_ERROR")

    with write_transaction(db) as now:
        require_role(db, actor, "ADMIN")
        if db.execute("SELECT 1 FROM equipment WHERE id = ?", (equipment_id,)).fetchone() is None:
            raise BookingError("NOT_FOUND")
        if starts_at <= now:
            raise BookingError("VALIDATION_ERROR")
        conflict = db.execute(
            """SELECT 1 FROM slots
               WHERE equipment_id = ? AND starts_at < ? AND ? < ends_at
               LIMIT 1""",
            (equipment_id, ends_at, starts_at),
        ).fetchone()
        if conflict is not None:
            raise BookingError("SLOT_OVERLAP")
        slot_id = db.execute(
            """INSERT INTO slots (equipment_id, starts_at, ends_at, status, created_at)
               VALUES (?, ?, ?, 'OPEN', ?)""",
            (equipment_id, starts_at, ends_at, now),
        ).lastrowid

    return {
        "id": slot_id, "equipment_id": equipment_id, "starts_at": format_utc_time(starts_at),
        "ends_at": format_utc_time(ends_at), "status": "OPEN",
    }


def close_slot(db, actor, slot_id):
    with write_transaction(db):
        require_role(db, actor, "ADMIN")
        slot = db.execute("SELECT status FROM slots WHERE id = ?", (slot_id,)).fetchone()
        if slot is None:
            raise BookingError("NOT_FOUND")
        if slot["status"] == "CLOSED":
            raise BookingError("SLOT_ALREADY_CLOSED")
        if has_active_booking(db, slot_id):
            raise BookingError("SLOT_HAS_ACTIVE_BOOKING")
        db.execute("UPDATE slots SET status = 'CLOSED' WHERE id = ?", (slot_id,))
    return {"id": slot_id, "status": "CLOSED"}
