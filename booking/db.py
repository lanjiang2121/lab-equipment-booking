"""共用同一个 SQLite 文件，在请求结束时释放连接。"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import current_app, g

from .errors import BookingError, is_busy


def connect(path, *, timeout=3.0):
    if not Path(path).is_absolute():
        raise ValueError("DATABASE 需要 SQLite 文件的绝对路径")
    db = sqlite3.connect(path, timeout=timeout, autocommit=True)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def write_transaction(db):
    """命令独占事务边界。取得写锁后读取一次 UTC 整数秒。"""
    if db.in_transaction:
        raise RuntimeError("写命令需要一个未开启事务的连接")
    try:
        db.execute("BEGIN IMMEDIATE")
        now = db.execute("SELECT unixepoch()").fetchone()[0]
        yield now
        db.execute("COMMIT")
    except BaseException as exc:
        if db.in_transaction:
            db.execute("ROLLBACK")
        if isinstance(exc, sqlite3.Error) and is_busy(exc):
            raise BookingError("DB_BUSY") from exc
        raise
