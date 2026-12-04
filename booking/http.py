"""同源 JSON 写入口。宿主可复用 json_write 装饰 C 的管理员路由。"""

import hmac
import sqlite3
from functools import wraps

from flask import Blueprint, current_app, jsonify, request, session
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge

from .db import get_db
from .errors import BookingError, is_busy
from .service import cancel_student_booking, create_booking, positive_id, require_role


bp = Blueprint("booking", __name__)


def json_write(role, *, success=200):
    def decorate(view):
        @wraps(view)
        def endpoint(**params):
            try:
                actor = session.get("user_id")
                if actor is None:
                    raise BookingError("UNAUTHENTICATED")
                db = get_db()
                require_role(db, actor, role)
                token = session.get("csrf_token")
                received = request.headers.get("X-CSRF-Token", "")
                if not isinstance(token, str) or not token or not hmac.compare_digest(
                    received.encode(), token.encode()
                ):
                    raise BookingError("CSRF_INVALID")
                if request.mimetype != "application/json":
                    raise BookingError("UNSUPPORTED_MEDIA_TYPE")
                try:
                    payload = request.get_json()
                except RequestEntityTooLarge as exc:
                    raise BookingError("PAYLOAD_TOO_LARGE") from exc
                except BadRequest as exc:
                    raise BookingError("INVALID_JSON") from exc
                if not isinstance(payload, dict):
                    raise BookingError("VALIDATION_ERROR")
                data = view(db, actor, payload, **params)
                response = jsonify(data=data)
                response.status_code = success
            except BookingError as exc:
                response = _error_response(exc)
            except Exception as exc:
                if isinstance(exc, sqlite3.Error) and is_busy(exc):
                    response = _error_response(BookingError("DB_BUSY"))
                else:
                    current_app.logger.exception("JSON 写操作失败")
                    response = _error_response(BookingError("INTERNAL_ERROR"))
            response.cache_control.no_store = True
            return response
        return endpoint
    return decorate


def _error_response(error):
    response = jsonify(error={"code": error.code, "message": str(error)})
    response.status_code = error.status
    return response


def path_id(value):
    if not value.isascii() or not value.isdecimal():
        raise BookingError("VALIDATION_ERROR")
    digits = value.lstrip("0")
    if not digits or len(digits) > 19:
        raise BookingError("VALIDATION_ERROR")
    return positive_id(int(digits))


@bp.post("/api/bookings")
@json_write("STUDENT", success=201)
def submit(db, actor, payload):
    if payload.keys() != {"slot_id"}:
        raise BookingError("VALIDATION_ERROR")
    return create_booking(db, actor, positive_id(payload["slot_id"]))


@bp.post("/api/bookings/<booking_id>/cancel")
@json_write("STUDENT")
def cancel(db, actor, payload, booking_id):
    if payload:
        raise BookingError("VALIDATION_ERROR")
    return cancel_student_booking(db, actor, path_id(booking_id))
