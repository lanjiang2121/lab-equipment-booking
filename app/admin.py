"""管理员页面与器材登记入口。"""

from unicodedata import category

from flask import Blueprint, after_this_request, render_template, request, url_for

from booking.db import get_db, write_transaction
from booking.errors import BookingError
from booking.http import json_write
from booking.service import require_role

from .auth import forbidden, page_login_required
from .equipment import list_equipment


bp = Blueprint("admin", __name__)
bp.register_error_handler(403, forbidden)


@bp.get("/admin")
@page_login_required("ADMIN")
def dashboard():
    return render_template(
        "admin/equipment.html",
        equipment=list_equipment(get_db()),
        selected_id=request.args.get("equipment_id", type=int),
    )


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

    @after_this_request
    def select_new_equipment(response):
        if response.status_code == 201:
            response.headers["Location"] = url_for("admin.dashboard", equipment_id=equipment_id)
        return response

    return {"id": equipment_id, "name": name, "description": description, "status": "REGISTERED"}
