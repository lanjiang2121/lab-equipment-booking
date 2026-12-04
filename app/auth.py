"""C 模块的登录、退出和 HTML 页面角色保护。"""

from functools import wraps
from secrets import compare_digest, token_urlsafe

from flask import Blueprint, abort, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from booking.db import get_db
from booking.errors import BookingError
from booking.service import positive_id


bp = Blueprint("auth", __name__)
UNKNOWN_USER_HASH = generate_password_hash(token_urlsafe(32))


def current_user():
    try:
        user_id = positive_id(session.get("user_id"))
    except BookingError:
        return None
    return get_db().execute(
        "SELECT id, username, role FROM users WHERE id = ?", (user_id,)
    ).fetchone()


def page_login_required(*roles):
    """保护 HTML 页面，按用户表中的当前角色授权。"""
    def decorate(view):
        @wraps(view)
        def protected(**kwargs):
            user = current_user()
            if user is None:
                return redirect(url_for("auth.login_page"))
            if roles and user["role"] not in roles:
                abort(403, description="当前账号没有访问此页面的权限。")
            g.current_user = user
            return view(**kwargs)
        return protected
    return decorate


def require_form_csrf():
    expected = session.get("csrf_token")
    received = request.form.get("csrf_token", "")
    if not isinstance(expected, str) or not expected or not compare_digest(
        expected.encode("utf-8"), received.encode("utf-8")
    ):
        abort(403, description="页面令牌已失效，请重新打开登录页。")


@bp.get("/login")
def login_page():
    if not session.get("csrf_token"):
        session["csrf_token"] = token_urlsafe(32)
    return render_template("auth/login.html")


@bp.post("/login")
def login():
    require_form_csrf()
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    user = get_db().execute(
        "SELECT id, role, password_hash FROM users WHERE username = ?", (username,)
    ).fetchone()
    password_hash = user["password_hash"] if user is not None else UNKNOWN_USER_HASH
    password_matches = check_password_hash(password_hash, password)
    if user is None or not password_matches:
        return render_template("auth/login.html", error="用户名或密码错误。"), 401

    session.clear()
    session["user_id"] = user["id"]
    session["csrf_token"] = token_urlsafe(32)
    section = "admin" if user["role"] == "ADMIN" else "equipment"
    return redirect(url_for("auth.landing", section=section), code=303)


@bp.post("/logout")
@page_login_required()
def logout():
    require_form_csrf()
    session.clear()
    return redirect(url_for("auth.login_page"), code=303)


@bp.get("/<any(admin,equipment):section>")
@page_login_required("ADMIN", "STUDENT")
def landing(section):
    if section == "admin" and g.current_user["role"] != "ADMIN":
        abort(403, description="当前账号没有访问此页面的权限。")
    heading = "管理员入口" if section == "admin" else "器材入口"
    return render_template("auth/landing.html", heading=heading)


@bp.errorhandler(403)
def forbidden(error):
    return render_template("auth/forbidden.html", message=error.description), 403


@bp.after_app_request
def protect_session_response(response):
    if request.blueprint == bp.name or session.get("user_id") is not None:
        response.cache_control.no_store = True
    return response
