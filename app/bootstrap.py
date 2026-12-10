"""显式初始化 SQLite，并按需创建本地联调样例。"""

import secrets
import sqlite3
from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from booking.db import get_db, write_transaction
from booking.errors import BookingError


DEMO_USERS = (
    ("demo_admin", "ADMIN"),
    ("demo_student1", "STUDENT"),
    ("demo_student2", "STUDENT"),
)
DEMO_EQUIPMENT = "样例相机"
ACTIVE_BOOKING_INDEX = """
CREATE UNIQUE INDEX ux_bookings_active_slot
ON bookings(slot_id)
WHERE status IN ('PENDING', 'APPROVED')
"""


def check_existing_booking_status(db):
    """拒绝不符合项目状态约束的旧表，不在初始化时迁移已有数据。"""
    definition = db.execute(
        "SELECT sql FROM sqlite_schema WHERE type = 'table' AND name = ?",
        ("bookings",),
    ).fetchone()
    if definition is None:
        return
    # 只识别应用维护的状态约束，仅出现 REJECTED 字样并不能证明约束兼容。
    expected = (
        ",status TEXT NOT NULL CHECK ("
        "status IN ('PENDING', 'APPROVED', 'CANCELLED', 'REJECTED')),"
    )
    if "".join(expected.split()) not in "".join((definition["sql"] or "").split()):
        raise click.ClickException(
            "旧数据库的预约状态约束与当前契约不一致（需要支持 REJECTED）。"
            "原数据库未修改；如需新建演示库，请将 BOOKING_DATABASE 指向新的 SQLite 文件，"
            "再运行 init-db --demo。"
        )


def check_active_booking_index(db):
    definition = db.execute(
        "SELECT sql FROM sqlite_schema WHERE type = 'index' AND name = ?",
        ("ux_bookings_active_slot",),
    ).fetchone()
    if definition is None or "".join(definition["sql"].split()) != "".join(
        ACTIVE_BOOKING_INDEX.split()
    ):
        raise click.ClickException("已有数据库的有效预约索引与当前契约不一致。请使用新的数据库路径。")


def seed_demo(db, now):
    credentials = []
    for username, role in DEMO_USERS:
        user = db.execute(
            "SELECT role FROM users WHERE username = ?", (username,)
        ).fetchone()
        if user is not None:
            if user["role"] != role:
                raise click.ClickException(f"样例用户名 {username} 已被其他角色使用。")
            continue

        password = secrets.token_urlsafe(16)
        db.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, generate_password_hash(password), role),
        )
        credentials.append((username, password))

    db.execute(
        """
        INSERT INTO equipment (name, description, created_at)
        SELECT ?, ?, ?
        WHERE NOT EXISTS (SELECT 1 FROM equipment WHERE name = ?)
        """,
        (DEMO_EQUIPMENT, "供本地联调使用", now, DEMO_EQUIPMENT),
    )
    return credentials


@click.command("init-db")
@click.option("--demo", is_flag=True, help="添加一位管理员、两位学生和一台样例相机。")
@with_appcontext
def init_db_command(demo):
    """初始化应用使用的 SQLite 数据库。"""
    database = Path(current_app.config["DATABASE"])
    credentials = []
    try:
        database.parent.mkdir(parents=True, exist_ok=True)
        with current_app.open_resource("schema.sql") as schema:
            statements = schema.read().decode("utf-8")
        db = get_db()
        with write_transaction(db) as now:
            check_existing_booking_status(db)
            db.executescript(statements)
            check_active_booking_index(db)
            if demo:
                credentials = seed_demo(db, now)
    except (OSError, sqlite3.Error, BookingError) as exc:
        raise click.ClickException(f"数据库初始化失败：{exc}") from exc

    click.echo(f"数据库已初始化：{database}")
    if demo:
        if credentials:
            click.echo("本次新增的样例账号及临时密码：")
            for username, password in credentials:
                click.echo(f"{username}: {password}")
        else:
            click.echo("样例账号已存在，沿用原密码。")
