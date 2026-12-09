"""D 模块：学生本人的预约查询与「我的预约」页面。"""

import sqlite3

from flask import Blueprint, current_app, g, jsonify, render_template, session

from booking.db import get_db
from booking.errors import BookingError, is_busy
from booking.service import require_role

from .admin_bookings import BOOKING_STATUS_LABELS
from .auth import forbidden, page_login_required
from .slots import display_slot_period, format_utc_time


bp = Blueprint("me", __name__)
bp.register_error_handler(403, forbidden)


def list_my_bookings(db, student_id):
    """按会话学生过滤本人的预约，倒序返回并派生结束标记。

    `is_ended` 只在该函数内按 `unixepoch()` 计算一次：开始时刻之后仍在进行的
    预约不算结束，到达 `ends_at` 才算，且不改变数据库中的预约状态。
    """
    now = db.execute("SELECT unixepoch()").fetchone()[0]
    rows = db.execute(
        """SELECT b.id, b.slot_id, s.equipment_id, e.name AS equipment_name,
                  s.starts_at, s.ends_at, b.status
           FROM bookings AS b
           JOIN slots AS s ON s.id = b.slot_id
           JOIN equipment AS e ON e.id = s.equipment_id
           WHERE b.student_id = ?
           ORDER BY b.id DESC""",
        (student_id,),
    )
    return [
        dict(
            row,
            starts_at=format_utc_time(row["starts_at"]),
            ends_at=format_utc_time(row["ends_at"]),
            is_ended=bool(now >= row["ends_at"]),
        )
        for row in rows
    ]


def _current_student(db):
    actor = session.get("user_id")
    if actor is None:
        raise BookingError("UNAUTHENTICATED")
    require_role(db, actor, "STUDENT")
    return actor


@bp.get("/api/me/bookings")
def my_bookings_api():
    try:
        db = get_db()
        response = jsonify(data={"items": list_my_bookings(db, _current_student(db))})
    except (BookingError, sqlite3.Error, OverflowError) as exc:
        if isinstance(exc, BookingError):
            error = exc
        elif isinstance(exc, sqlite3.Error) and is_busy(exc):
            error = BookingError("DB_BUSY")
        else:
            current_app.logger.exception("读取本人预约失败")
            error = BookingError("INTERNAL_ERROR")
        response = jsonify(error={"code": error.code, "message": str(error)})
        response.status_code = error.status
    response.cache_control.no_store = True
    return response


@bp.get("/me/bookings")
@page_login_required("STUDENT")
def my_bookings_page():
    return render_template(
        "me/bookings.html",
        items=list_my_bookings(get_db(), g.current_user["id"]),
        status_labels=BOOKING_STATUS_LABELS,
        display_slot_period=display_slot_period,
    )


@bp.errorhandler(sqlite3.Error)
@bp.errorhandler(OverflowError)
def unavailable_page(_exc):
    error = BookingError("INTERNAL_ERROR")
    response = render_template("me/unavailable.html", message=str(error))
    return response, error.status
