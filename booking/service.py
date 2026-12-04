"""预约领域写命令及 A、C 复用的只读判定。"""

import sqlite3

from .db import write_transaction
from .errors import BookingError


ACTIVE_PREDICATE = "status IN ('PENDING', 'APPROVED')"
MAX_ID = 2**63 - 1


def positive_id(value):
    if type(value) is not int or not 0 < value <= MAX_ID:
        raise BookingError("VALIDATION_ERROR")
    return value


def require_role(db, actor_id, role):
    if type(actor_id) is not int or not 0 < actor_id <= MAX_ID:
        raise BookingError("UNAUTHENTICATED")
    user = db.execute("SELECT role FROM users WHERE id = ?", (actor_id,)).fetchone()
    if user is None:
        raise BookingError("UNAUTHENTICATED")
    if user[0] != role:
        raise BookingError("FORBIDDEN")


def has_active_booking(db, slot_id):
    return db.execute(
        f"SELECT 1 FROM bookings WHERE slot_id = ? AND {ACTIVE_PREDICATE} LIMIT 1",
        (slot_id,),
    ).fetchone() is not None


def slot_unavailable_reason(db, slot_id, now_utc):
    slot = db.execute(
        f"""SELECT s.status, s.starts_at,
                   EXISTS (SELECT 1 FROM bookings WHERE slot_id = s.id AND {ACTIVE_PREDICATE})
            FROM slots AS s WHERE s.id = ?""",
        (slot_id,),
    ).fetchone()
    if slot is None:
        raise BookingError("NOT_FOUND")
    status, starts_at, occupied = slot
    if status != "OPEN":
        return "SLOT_CLOSED"
    if now_utc >= starts_at:
        return "SLOT_NOT_BOOKABLE"
    if occupied:
        return "SLOT_OCCUPIED"
    return None


def create_booking(db, actor_id, slot_id):
    with write_transaction(db) as now:
        require_role(db, actor_id, "STUDENT")
        positive_id(slot_id)
        reason = slot_unavailable_reason(db, slot_id, now)
        if reason:
            raise BookingError(reason)
        try:
            booking_id = db.execute(
                """INSERT INTO bookings
                   (slot_id, student_id, status, created_at, updated_at, updated_by_user_id)
                   VALUES (?, ?, 'PENDING', ?, ?, ?)""",
                (slot_id, actor_id, now, now, actor_id),
            ).lastrowid
        except sqlite3.IntegrityError as exc:
            if (
                exc.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE
                and str(exc) == "UNIQUE constraint failed: bookings.slot_id"
            ):
                raise BookingError("SLOT_OCCUPIED") from exc
            raise
    return {"id": booking_id, "slot_id": slot_id, "status": "PENDING"}


def _transition(db, actor_id, booking_id, role, new_status):
    with write_transaction(db) as now:
        require_role(db, actor_id, role)
        positive_id(booking_id)
        booking = db.execute(
            """SELECT b.slot_id, b.student_id, b.status, s.starts_at, s.ends_at
               FROM bookings b JOIN slots s ON s.id = b.slot_id WHERE b.id = ?""",
            (booking_id,),
        ).fetchone()
        if booking is None:
            raise BookingError("NOT_FOUND")
        slot_id, owner_id, status, start, end = booking
        if role == "STUDENT" and owner_id != actor_id:
            raise BookingError("FORBIDDEN")
        admin_cancel = role == "ADMIN" and new_status == "CANCELLED"
        allowed = ("PENDING", "APPROVED") if admin_cancel else ("PENDING",)
        if status not in allowed:
            raise BookingError("BOOKING_STATE_CONFLICT")
        if admin_cancel and start <= now < end:
            raise BookingError("BOOKING_IN_PROGRESS")
        if new_status == "APPROVED" and now >= start:
            raise BookingError("BOOKING_TIME_CONFLICT")
        changed = db.execute(
            """UPDATE bookings SET status = ?, updated_at = ?, updated_by_user_id = ?
               WHERE id = ? AND status = ?""",
            (new_status, now, actor_id, booking_id, status),
        ).rowcount
        if changed != 1:
            raise BookingError("BOOKING_STATE_CONFLICT")
    return {"id": booking_id, "slot_id": slot_id, "status": new_status}


def cancel_student_booking(db, actor_id, booking_id):
    return _transition(db, actor_id, booking_id, "STUDENT", "CANCELLED")


def approve_booking(db, actor_id, booking_id):
    return _transition(db, actor_id, booking_id, "ADMIN", "APPROVED")


def reject_booking(db, actor_id, booking_id):
    return _transition(db, actor_id, booking_id, "ADMIN", "REJECTED")


def cancel_admin_booking(db, actor_id, booking_id):
    return _transition(db, actor_id, booking_id, "ADMIN", "CANCELLED")
