"""管理员的器材和时段入口。"""

import sqlite3
from unicodedata import category

from flask import (
    Blueprint, after_this_request, current_app, jsonify, make_response, render_template, request,
    session, url_for,
)

from booking.db import get_db, write_transaction
from booking.errors import BookingError, is_busy
from booking.http import json_write, path_id
from booking.service import require_role

from .auth import forbidden, page_login_required
from .equipment import list_equipment
from .slots import display_slot_period, list_slot_schedule, open_slot, parse_slot_time


bp = Blueprint("admin", __name__)
bp.register_error_handler(403, forbidden)


@bp.get("/admin")
@page_login_required("ADMIN")
def dashboard():
    db = get_db()
    equipment = list_equipment(db)
    selection_requested = "equipment_id" in request.args
    selected = equipment[0] if equipment else None
    if selection_requested:
        selected_id = request.args.get("equipment_id", type=int)
        selected = next((item for item in equipment if item["id"] == selected_id), None)
    return render_template(
        "admin/equipment.html",
        equipment=equipment,
        selected=selected,
        selection_unavailable=selection_requested and selected is None,
        slots=list_slot_schedule(db, selected["id"]) if selected else [],
        display_slot_period=display_slot_period,
    )


@bp.errorhandler(sqlite3.Error)
@bp.errorhandler(OverflowError)
def unavailable_page(exc):
    if isinstance(exc, sqlite3.Error) and is_busy(exc):
        error = BookingError("DB_BUSY")
    else:
        current_app.logger.exception("读取管理页面失败")
        error = BookingError("INTERNAL_ERROR")
    response = make_response(render_template("admin/unavailable.html", message=str(error)), error.status)
    response.cache_control.no_store = True
    return response


def _select_equipment_after_creation(equipment_id):
    @after_this_request
    def location(response):
        if response.status_code == 201:
            response.headers["Location"] = url_for("admin.dashboard", equipment_id=equipment_id)
        return response


@bp.post("/api/admin/equipment")
@json_write("ADMIN", success=201)
def register_equipment(db, actor, payload):
    if payload.keys() not in ({"name"}, {"name", "description"}):
        raise BookingError("VALIDATION_ERROR")
    name = payload["name"]
    description = payload.get("description", "")
    if not isinstance(name, str) or not isinstance(description, str):
        raise BookingError("VALIDATION_ERROR")
    name = name.strip()
    if not name or any(category(char) == "Cc" for char in name):
        raise BookingError("VALIDATION_ERROR")
    try:
        name.encode("utf-8")
        description.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise BookingError("VALIDATION_ERROR") from exc

    with write_transaction(db) as now:
        require_role(db, actor, "ADMIN")
        equipment_id = db.execute(
            "INSERT INTO equipment (name, description, created_at) VALUES (?, ?, ?)",
            (name, description, now),
        ).lastrowid

    _select_equipment_after_creation(equipment_id)
    return {"id": equipment_id, "name": name, "description": description, "status": "REGISTERED"}


@bp.post("/api/admin/equipment/<equipment_id>/slots")
@json_write("ADMIN", success=201)
def open_equipment_slot(db, actor, payload, equipment_id):
    if payload.keys() != {"starts_at", "ends_at"}:
        raise BookingError("VALIDATION_ERROR")
    equipment_id = path_id(equipment_id)
    starts_at = parse_slot_time(payload["starts_at"])
    ends_at = parse_slot_time(payload["ends_at"])
    slot = open_slot(db, actor, equipment_id, starts_at, ends_at)
    _select_equipment_after_creation(equipment_id)
    return slot


@bp.get("/api/admin/slots")
def slot_schedule():
    try:
        actor = session.get("user_id")
        if actor is None:
            raise BookingError("UNAUTHENTICATED")
        db = get_db()
        require_role(db, actor, "ADMIN")
        equipment_id = request.args.get("equipment_id")
        if equipment_id is not None:
            equipment_id = path_id(equipment_id)
        response = jsonify(data={"items": list_slot_schedule(db, equipment_id)})
    except (BookingError, sqlite3.Error, OverflowError) as exc:
        if isinstance(exc, BookingError):
            error = exc
        elif isinstance(exc, sqlite3.Error) and is_busy(exc):
            error = BookingError("DB_BUSY")
        else:
            current_app.logger.exception("读取时段安排失败")
            error = BookingError("INTERNAL_ERROR")
        response = jsonify(error={"code": error.code, "message": str(error)})
        response.status_code = error.status
    response.cache_control.no_store = True
    return response
