"""C 模块提供的 Flask 应用入口。"""

import os
from pathlib import Path

from flask import Flask, jsonify
from flask.sessions import SecureCookieSessionInterface

import booking

from .admin import bp as admin_bp
from .auth import bp as auth_bp
from .bootstrap import init_db_command
from .equipment import bp as equipment_bp
from .me import bp as me_bp


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    default_database = Path(app.instance_path) / "booking.sqlite3"
    app.config.from_mapping(
        DATABASE=os.environ.get("BOOKING_DATABASE") or default_database,
        SECRET_KEY=os.environ.get("BOOKING_SECRET_KEY"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if config is not None:
        app.config.from_mapping(config)
    if not app.secret_key:
        raise RuntimeError("请设置 BOOKING_SECRET_KEY 后启动应用。")

    app.config["DATABASE"] = str(Path(app.config["DATABASE"]).expanduser().resolve())
    app.session_interface = SecureCookieSessionInterface()
    app.session_interface.salt = f"booking-session:{app.config['DATABASE']}"

    booking.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(equipment_bp)
    app.register_blueprint(me_bp)
    app.cli.add_command(init_db_command)

    @app.get("/")
    def index():
        return jsonify(data={"status": "ok"})

    return app
