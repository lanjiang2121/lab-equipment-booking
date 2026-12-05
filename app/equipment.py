"""A 模块的器材目录、可约时段查询及同源入口。"""

from datetime import UTC, datetime, timedelta, timezone

from flask import Blueprint, current_app, render_template, request
from werkzeug.exceptions import HTTPException, MethodNotAllowed

from booking import service as booking_service
from booking.db import get_db
from booking.errors import BookingError
from booking.http import json_read, path_id

from .auth import current_user, page_login_required


bp = Blueprint("equipment", __name__)
EQUIPMENT_ROLES = ("STUDENT", "ADMIN")
EQUIPMENT_API_PATH = "/api/equipment"
UTC_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
MAX_RFC3339_SECOND = (datetime.max.replace(tzinfo=UTC) - UTC_EPOCH) // timedelta(seconds=1)
BEIJING = timezone(timedelta(hours=8))


def list_equipment(db):
    """读取已登记器材，供页面、JSON 与管理员选择器复用。"""
    rows = db.execute(
        "SELECT id, name, description, 'REGISTERED' AS status FROM equipment ORDER BY id"
    )
    return [dict(row) for row in rows]


def _utc_text(seconds):
    value = UTC_EPOCH + timedelta(seconds=seconds)
    return value.isoformat(timespec="seconds").removesuffix("+00:00") + "Z"


def _display_slot_period(slot):
    times = (datetime.fromisoformat(slot["starts_at"]), datetime.fromisoformat(slot["ends_at"]))
    try:
        return tuple(
            value.astimezone(BEIJING).isoformat(sep=" ", timespec="seconds")
            for value in times
        )
    except OverflowError:
        return slot["starts_at"], slot["ends_at"]


def get_equipment_availability(db, equipment_id):
    """在一个读快照中查询器材及其当前可约时段。"""
    db.execute("BEGIN")
    try:
        equipment = db.execute(
            "SELECT id, name, description FROM equipment WHERE id = ?", (equipment_id,)
        ).fetchone()
        if equipment is None:
            raise BookingError("NOT_FOUND")

        now_utc = db.execute("SELECT unixepoch()").fetchone()[0]
        # 跳过旧库中无法按接口约定表示的时间。候选时段仍由 B 判定。
        candidates = db.execute(
            """SELECT id, equipment_id, starts_at, ends_at, status
               FROM slots
               WHERE equipment_id = ? AND starts_at > ? AND ends_at <= ?
               ORDER BY starts_at, id""",
            (equipment_id, now_utc, MAX_RFC3339_SECOND),
        ).fetchall()
        available = [
            slot for slot in candidates
            if booking_service.slot_unavailable_reason(db, slot["id"], now_utc) is None
        ]
    finally:
        if db.in_transaction:
            db.execute("ROLLBACK")

    return dict(equipment), [
        dict(
            slot,
            starts_at=_utc_text(slot["starts_at"]),
            ends_at=_utc_text(slot["ends_at"]),
            is_bookable=True,
        )
        for slot in available
    ]


def _require_equipment_user():
    user = current_user()
    if user is None:
        raise BookingError("UNAUTHENTICATED")
    if user["role"] not in EQUIPMENT_ROLES:
        raise BookingError("FORBIDDEN")


@bp.get("/equipment")
@page_login_required(*EQUIPMENT_ROLES)
def equipment_page():
    return render_template("equipment/list.html", items=list_equipment(get_db()))


@bp.get(EQUIPMENT_API_PATH)
@json_read
def equipment_api():
    _require_equipment_user()
    return {"items": list_equipment(get_db())}


@bp.get("/equipment/<equipment_id>")
@page_login_required(*EQUIPMENT_ROLES)
def equipment_detail(equipment_id):
    try:
        equipment, items = get_equipment_availability(get_db(), path_id(equipment_id))
    except BookingError as error:
        message = "找不到器材" if error.code == "NOT_FOUND" else str(error)
        return render_template("equipment/detail.html", error=message), error.status
    periods = [(slot, _display_slot_period(slot)) for slot in items]
    return render_template("equipment/detail.html", equipment=equipment, periods=periods)


@bp.get(f"{EQUIPMENT_API_PATH}/<equipment_id>/slots")
@json_read
def equipment_slots_api(equipment_id):
    _require_equipment_user()
    _, items = get_equipment_availability(get_db(), path_id(equipment_id))
    return {"items": items}


@bp.app_errorhandler(MethodNotAllowed)
def equipment_method_not_allowed(error):
    try:
        endpoint, _ = current_app.create_url_adapter(request).match(method="GET")
    except HTTPException:
        return error
    if endpoint not in ("equipment.equipment_api", "equipment.equipment_slots_api"):
        return error
    response = error.get_response()
    response.set_data(current_app.json.dumps({
        "error": {"code": "METHOD_NOT_ALLOWED", "message": "请求方法不受支持"}
    }))
    response.mimetype = "application/json"
    response.cache_control.no_store = True
    return response
