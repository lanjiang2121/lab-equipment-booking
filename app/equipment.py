"""A 模块的器材目录查询与同源入口。"""

from flask import Blueprint, current_app, render_template, request
from werkzeug.exceptions import MethodNotAllowed

from booking.db import get_db
from booking.errors import BookingError
from booking.http import json_read

from .auth import current_user, page_login_required


bp = Blueprint("equipment", __name__)
EQUIPMENT_ROLES = ("STUDENT", "ADMIN")
EQUIPMENT_API_PATH = "/api/equipment"


def list_equipment(db):
    """读取已登记器材，供页面、JSON 与管理员选择器复用。"""
    rows = db.execute(
        "SELECT id, name, description, 'REGISTERED' AS status FROM equipment ORDER BY id"
    )
    return [dict(row) for row in rows]


@bp.get("/equipment")
@page_login_required(*EQUIPMENT_ROLES)
def equipment_page():
    return render_template("equipment/list.html", items=list_equipment(get_db()))


@bp.get(EQUIPMENT_API_PATH)
@json_read
def equipment_api():
    user = current_user()
    if user is None:
        raise BookingError("UNAUTHENTICATED")
    if user["role"] not in EQUIPMENT_ROLES:
        raise BookingError("FORBIDDEN")
    return {"items": list_equipment(get_db())}


@bp.app_errorhandler(MethodNotAllowed)
def equipment_method_not_allowed(error):
    if request.path != EQUIPMENT_API_PATH:
        return error
    response = error.get_response()
    response.set_data(current_app.json.dumps({
        "error": {"code": "METHOD_NOT_ALLOWED", "message": "请求方法不受支持"}
    }))
    response.mimetype = "application/json"
    response.cache_control.no_store = True
    return response
