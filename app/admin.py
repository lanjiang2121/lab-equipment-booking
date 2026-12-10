"""管理员的器材、时段及预约入口。"""

import sqlite3
from functools import wraps
from unicodedata import category

from flask import (
    Blueprint, after_this_request, current_app, jsonify, make_response, render_template, request,
    session, url_for,
)

from booking.db import get_db, write_transaction
from booking.errors import BookingError, is_busy
from booking.http import json_write, path_id
from booking.service import approve_booking, cancel_admin_booking, reject_booking, require_role

from .admin_bookings import BOOKING_STATUS_LABELS, list_booking_schedule
from .auth import forbidden, page_login_required
from .equipment import list_equipment
from .slots import close_slot, display_slot_period, list_slot_schedule, open_slot, parse_slot_time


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
        booking_equipment_id=selected["id"] if selection_requested and selected else None,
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


def _action_id(payload, raw_id):
    if payload:
        raise BookingError("VALIDATION_ERROR")
    return path_id(raw_id)


@bp.post("/api/admin/slots/<slot_id>/close")
@json_write("ADMIN")
def close_slot_request(db, actor, payload, slot_id):
    return close_slot(db, actor, _action_id(payload, slot_id))


def _admin_json_items(view):
    @wraps(view)
    def endpoint():
        try:
            actor = session.get("user_id")
            if actor is None:
                raise BookingError("UNAUTHENTICATED")
            db = get_db()
            require_role(db, actor, "ADMIN")
            response = jsonify(data={"items": view(db)})
        except (BookingError, sqlite3.Error, OverflowError) as exc:
            if isinstance(exc, BookingError):
                error = exc
            elif isinstance(exc, sqlite3.Error) and is_busy(exc):
                error = BookingError("DB_BUSY")
            else:
                current_app.logger.exception("读取管理员安排失败")
                error = BookingError("INTERNAL_ERROR")
            response = jsonify(error={"code": error.code, "message": str(error)})
            response.status_code = error.status
        response.cache_control.no_store = True
        return response

    return endpoint


@bp.get("/api/admin/slots")
@_admin_json_items
def slot_schedule(db):
    equipment = request.args.get("equipment_id")
    equipment_id = path_id(equipment) if equipment is not None else None
    return list_slot_schedule(db, equipment_id)


def _single_booking_filter(name):
    values = request.args.getlist(name)
    if len(values) > 1:
        raise BookingError("VALIDATION_ERROR")
    return (values[0] or None) if values else None


def _booking_filters():
    equipment_id, status = None, None
    invalid = []
    try:
        equipment = _single_booking_filter("equipment_id")
        if equipment is not None:
            equipment_id = path_id(equipment)
    except BookingError:
        invalid.append("器材")
    try:
        status = _single_booking_filter("status")
        if status is not None and status not in BOOKING_STATUS_LABELS:
            raise BookingError("VALIDATION_ERROR")
    except BookingError:
        invalid.append("状态")
        status = None
    return equipment_id, status, invalid


@bp.get("/api/admin/bookings")
@_admin_json_items
def booking_schedule_api(db):
    equipment_id, status, invalid = _booking_filters()
    if invalid:
        raise BookingError("VALIDATION_ERROR")
    return list_booking_schedule(db, equipment_id, status)


@bp.post("/api/admin/bookings/<booking_id>/approve")
@json_write("ADMIN")
def approve_booking_request(db, actor, payload, booking_id):
    return approve_booking(db, actor, _action_id(payload, booking_id))


@bp.post("/api/admin/bookings/<booking_id>/reject")
@json_write("ADMIN")
def reject_booking_request(db, actor, payload, booking_id):
    return reject_booking(db, actor, _action_id(payload, booking_id))


@bp.post("/api/admin/bookings/<booking_id>/cancel")
@json_write("ADMIN")
def cancel_booking_request(db, actor, payload, booking_id):
    return cancel_admin_booking(db, actor, _action_id(payload, booking_id))


@bp.get("/admin/bookings")
@page_login_required("ADMIN")
def booking_schedule_page():
    db = get_db()
    equipment_id, status, invalid = _booking_filters()
    items = [] if invalid else list_booking_schedule(db, equipment_id, status)
    equipment = list_equipment(db)
    missing_equipment = equipment_id is not None and all(item["id"] != equipment_id for item in equipment)
    return render_template(
        "admin/bookings.html",
        items=items,
        equipment=equipment,
        equipment_id=equipment_id,
        status=status,
        missing_equipment=missing_equipment,
        status_labels=BOOKING_STATUS_LABELS,
        invalid_filters=invalid,
        display_slot_period=display_slot_period,
    ), 422 if invalid else 200
