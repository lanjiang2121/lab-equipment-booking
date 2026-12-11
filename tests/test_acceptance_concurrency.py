"""故事 3.5 整站并发与事务验收：独立会话在同一临时库上竞争，核对响应与提交后数据。"""

import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier, Event

from flask import session
from werkzeug.security import generate_password_hash

from app import create_app
from booking.db import connect, get_db


START = datetime(2030, 1, 1, 6, tzinfo=UTC)
PASSWORD = "concurrency-password"
TOKEN = {"X-CSRF-Token": "race-token"}


def iso(moment):
    return moment.isoformat(timespec="seconds").replace("+00:00", "Z")


class ConcurrencyAcceptanceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "booking.sqlite3"
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-only", "DATABASE": self.database})
        result = self.app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.now = int((START - timedelta(hours=1)).timestamp())
        self.on_open = None

        @self.app.before_request
        def test_hooks():
            db = get_db()
            db.create_function("unixepoch", 0, lambda: self.now)
            if self.on_open:
                self.on_open(db, session.get("user_id"))

        password_hash = generate_password_hash(PASSWORD)
        with closing(connect(self.database)) as db:
            db.executemany(
                "INSERT INTO users (id, username, password_hash, role) VALUES (?, ?, ?, ?)",
                [
                    (1, "admin", password_hash, "ADMIN"),
                    (2, "jia", password_hash, "STUDENT"),
                    (3, "yi", password_hash, "STUDENT"),
                ],
            )

    # ---------- 基础设施 ----------

    def client(self, user_id):
        client = self.app.test_client()
        with client.session_transaction() as stored:
            stored.update(user_id=user_id, csrf_token=TOKEN["X-CSRF-Token"])
        return client

    def post(self, user_id, url, payload=None):
        return self.client(user_id).post(url, json=payload or {}, headers=TOKEN)

    def open_slot(self, offset_hours, duration=1):
        start = START + timedelta(hours=offset_hours)
        equipment = self.post(1, "/api/admin/equipment", {"name": f"样例器材{offset_hours}"})
        self.assertEqual(equipment.status_code, 201)
        response = self.post(
            1, f"/api/admin/equipment/{equipment.get_json()['data']['id']}/slots",
            {"starts_at": iso(start), "ends_at": iso(start + timedelta(hours=duration))},
        )
        self.assertEqual(response.status_code, 201, response.get_data(as_text=True))
        return response.get_json()["data"]["id"]

    def race(self, first_call, second_call, leader=None):
        """同一信号触发两个请求；leader 指定谁先拿到写锁。"""
        start = Barrier(2, timeout=5)
        locked, entering = Event(), Event()

        def hook(db, actor):
            start.wait()
            if leader is None:
                return
            if actor == leader:
                def clock_with_lock():
                    locked.set()
                    if not entering.wait(5):
                        raise RuntimeError("第二个连接未尝试写入")
                    return self.now
                db.create_function("unixepoch", 0, clock_with_lock)
            else:
                if not locked.wait(5):
                    raise RuntimeError("第一个连接未获得写锁")

                def observe(sql):
                    if sql == "BEGIN IMMEDIATE":
                        entering.set()

                db.set_trace_callback(observe)

        self.on_open = hook
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(first_call)
                second = pool.submit(second_call)
                return first.result(timeout=20), second.result(timeout=20)
        finally:
            self.on_open = None

    def rows(self, sql, params=()):
        with closing(connect(self.database)) as db:
            return [tuple(row) for row in db.execute(sql, params)]

    def active_count(self, slot_id):
        return self.rows(
            "SELECT COUNT(*) FROM bookings WHERE slot_id = ? AND status IN ('PENDING','APPROVED')",
            (slot_id,),
        )[0][0]

    def bookable_ids(self, user_id, equipment_id):
        response = self.client(user_id).get(f"/api/equipment/{equipment_id}/slots")
        self.assertEqual(response.status_code, 200)
        return [item["id"] for item in response.get_json()["data"]["items"]]

    def my_ids(self, user_id):
        return [item["id"] for item in self.client(user_id).get("/api/me/bookings").get_json()["data"]["items"]]

    def schedule(self):
        return self.client(1).get("/api/admin/bookings").get_json()["data"]["items"]

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.get_data(as_text=True))
        self.assertEqual(response.get_json()["error"]["code"], code)

    # ---------- 断言 1：同一时段抢约 ----------

    def test_01_same_slot_race_keeps_exactly_one_pending(self):
        equipment_id = 1
        slot_id = self.open_slot(1)
        self.assertEqual(self.rows("SELECT equipment_id FROM slots WHERE id = ?", (slot_id,))[0][0], equipment_id)

        first, second = self.race(
            lambda: self.post(2, "/api/bookings", {"slot_id": slot_id}),
            lambda: self.post(3, "/api/bookings", {"slot_id": slot_id}),
        )
        self.assertCountEqual([first.status_code, second.status_code], [201, 409])
        winner, loser = (2, 3) if first.status_code == 201 else (3, 2)
        self.assert_error(second if first.status_code == 201 else first, 409, "SLOT_OCCUPIED")

        self.assertEqual(
            self.rows("SELECT student_id, status FROM bookings WHERE slot_id = ?", (slot_id,)),
            [(winner, "PENDING")],
        )
        self.assertEqual([(item["student_id"], item["status"]) for item in self.schedule()], [(winner, "PENDING")])
        self.assertEqual(len(self.my_ids(winner)), 1)
        self.assertEqual(self.my_ids(loser), [])
        self.assertNotIn(slot_id, self.bookable_ids(3, equipment_id))

    # ---------- 断言 2：通过与本人取消互斥 ----------

    def check_transition_race(self, leader):
        slot_id = self.open_slot(1)
        booking_id = self.post(2, "/api/bookings", {"slot_id": slot_id}).get_json()["data"]["id"]
        first, second = self.race(
            lambda: self.post(1, f"/api/admin/bookings/{booking_id}/approve"),
            lambda: self.post(2, f"/api/bookings/{booking_id}/cancel"),
            leader,
        )
        success, conflict = (first, second) if leader == 1 else (second, first)
        expected = "APPROVED" if leader == 1 else "CANCELLED"
        self.assertEqual(success.status_code, 200, success.get_data(as_text=True))
        self.assertEqual(success.get_json()["data"]["status"], expected)
        self.assert_error(conflict, 409, "BOOKING_STATE_CONFLICT")
        self.assertEqual(self.rows("SELECT status FROM bookings WHERE id = ?", (booking_id,)), [(expected,)])
        self.assertEqual(self.active_count(slot_id), 1 if expected == "APPROVED" else 0)
        # 三段视图必须与数据库同态：C 的安排、D 的本人记录、A 的可约列表。
        equipment_id = self.rows("SELECT equipment_id FROM slots WHERE id = ?", (slot_id,))[0][0]
        self.assertEqual(
            [(item["id"], item["status"]) for item in self.schedule() if item["id"] == booking_id],
            [(booking_id, expected)],
        )
        self.assertEqual(self.my_ids(2), [booking_id])
        if expected == "APPROVED":
            self.assertNotIn(slot_id, self.bookable_ids(3, equipment_id))
        else:
            self.assertIn(slot_id, self.bookable_ids(3, equipment_id))

    def test_02a_approval_wins_the_lock(self):
        self.check_transition_race(1)

    def test_02b_student_cancel_wins_the_lock(self):
        self.check_transition_race(2)

    # ---------- 断言 3：关闭与预约互斥 ----------

    def check_close_race(self, leader):
        slot_id = self.open_slot(1)
        first, second = self.race(
            lambda: self.post(2, "/api/bookings", {"slot_id": slot_id}),
            lambda: self.post(1, f"/api/admin/slots/{slot_id}/close"),
            leader,
        )
        if leader == 1:
            self.assertEqual(second.status_code, 200, second.get_data(as_text=True))
            self.assertEqual(second.get_json()["data"]["status"], "CLOSED")
            self.assert_error(first, 409, "SLOT_CLOSED")
            self.assertEqual(self.rows("SELECT status FROM slots WHERE id = ?", (slot_id,)), [("CLOSED",)])
            self.assertEqual(self.active_count(slot_id), 0)
            self.assertEqual(self.my_ids(2), [])
            self.assertEqual(self.schedule(), [])
            equipment_id = self.rows("SELECT equipment_id FROM slots WHERE id = ?", (slot_id,))[0][0]
            self.assertNotIn(slot_id, self.bookable_ids(3, equipment_id))
        else:
            self.assertEqual(first.status_code, 201, first.get_data(as_text=True))
            self.assert_error(second, 409, "SLOT_HAS_ACTIVE_BOOKING")
            self.assertEqual(self.rows("SELECT status FROM slots WHERE id = ?", (slot_id,)), [("OPEN",)])
            self.assertEqual(self.active_count(slot_id), 1)
            mine = self.my_ids(2)
            self.assertEqual(len(mine), 1)
            booking_id = mine[0]
            self.assertEqual(
                [(item["id"], item["status"]) for item in self.schedule()],
                [(booking_id, "PENDING")],
            )
            equipment_id = self.rows("SELECT equipment_id FROM slots WHERE id = ?", (slot_id,))[0][0]
            self.assertNotIn(slot_id, self.bookable_ids(3, equipment_id))

    def test_03a_close_wins_the_lock(self):
        self.check_close_race(1)

    def test_03b_booking_wins_the_lock(self):
        self.check_close_race(2)

    # ---------- 断言 4：写锁超时统一 503，释放后可重试 ----------

    def test_04_write_lock_timeout_returns_db_busy_and_data_stays_untouched(self):
        slot_id = self.open_slot(1)
        spare_id = self.open_slot(2)
        before = (
            self.rows("SELECT * FROM slots ORDER BY id"),
            self.rows("SELECT * FROM bookings ORDER BY id"),
            self.rows("SELECT * FROM equipment ORDER BY id"),
        )

        holder = connect(self.database, timeout=0)
        self.addCleanup(holder.close)
        holder.execute("BEGIN IMMEDIATE")
        try:
            submit = self.post(2, "/api/bookings", {"slot_id": slot_id})
            self.assert_error(submit, 503, "DB_BUSY")
            close = self.post(1, f"/api/admin/slots/{spare_id}/close")
            self.assert_error(close, 503, "DB_BUSY")
            after = (
                self.rows("SELECT * FROM slots ORDER BY id"),
                self.rows("SELECT * FROM bookings ORDER BY id"),
                self.rows("SELECT * FROM equipment ORDER BY id"),
            )
            self.assertEqual(after, before, "超时快照必须整行一致，不能只比状态列")
        finally:
            holder.execute("ROLLBACK")

        retry = self.post(2, "/api/bookings", {"slot_id": slot_id})
        self.assertEqual(retry.status_code, 201, retry.get_data(as_text=True))
        self.assertEqual(retry.get_json()["data"]["status"], "PENDING")
        closed = self.post(1, f"/api/admin/slots/{spare_id}/close")
        self.assertEqual(closed.status_code, 200, closed.get_data(as_text=True))
        self.assertEqual(closed.get_json()["data"]["status"], "CLOSED")
        self.assertEqual(self.active_count(slot_id), 1)
        self.assertEqual(self.rows("SELECT status FROM slots WHERE id = ?", (spare_id,)), [("CLOSED",)])