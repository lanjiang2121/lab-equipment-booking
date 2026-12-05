"""临时文件库上的 Flask 接入与竞争测试。C 的两类写入口在此模拟。"""

import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier, Event

from flask import Flask, g, session

from booking import init_app
from booking.db import connect, get_db, write_transaction
from booking.errors import BookingError
from booking.http import json_write, path_id
from booking.service import (
    approve_booking, cancel_admin_booking, has_active_booking, require_role,
    reject_booking, slot_unavailable_reason,
)


CREATE = "/api/bookings"
TOKEN = {"X-CSRF-Token": "test-token"}


class BookingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "test.db"
        self.now = 100
        self.on_open = None
        self.timeout = 3.0
        self.app = Flask(__name__)
        self.app.config.update(TESTING=True, SECRET_KEY="test-only", DATABASE=self.path)
        init_app(self.app)
        with closing(connect(self.path)) as db:
            db.executescript(Path(__file__).with_name("schema.sql").read_text("utf-8"))
            db.executescript("""
                INSERT INTO users VALUES
                    (1,'甲','fixture','STUDENT'),(2,'乙','fixture','STUDENT'),
                    (3,'管理员','fixture','ADMIN'),(4,'丙','fixture','STUDENT');
                INSERT INTO equipment VALUES (1,'相机','',0),(2,'光谱仪','',0);
                INSERT INTO slots VALUES
                    (21,1,200,300,'OPEN',0),(22,2,200,300,'OPEN',0);
            """)

        @self.app.before_request
        def use_test_clock():
            g.db = connect(self.path, timeout=self.timeout)
            g.db.create_function("unixepoch", 0, lambda: self.now)
            if self.on_open:
                self.on_open(g.db, session.get("user_id"))

        @self.app.post("/api/admin/bookings/<booking_id>/approve")
        @json_write("ADMIN")
        def approve(db, actor, payload, booking_id):
            return approve_booking(db, actor, path_id(booking_id))

        @self.app.post("/api/admin/bookings/<booking_id>/reject")
        @json_write("ADMIN")
        def reject(db, actor, payload, booking_id):
            if payload:
                raise BookingError("VALIDATION_ERROR")
            return reject_booking(db, actor, path_id(booking_id))

        @self.app.post("/api/admin/bookings/<booking_id>/cancel")
        @json_write("ADMIN")
        def admin_cancel(db, actor, payload, booking_id):
            return cancel_admin_booking(db, actor, path_id(booking_id))

        @self.app.post("/api/admin/slots/<slot_id>/close")
        @json_write("ADMIN")
        def close_slot(db, actor, payload, slot_id):
            slot_id = path_id(slot_id)
            with write_transaction(db):
                require_role(db, actor, "ADMIN")
                if has_active_booking(db, slot_id):
                    raise BookingError("SLOT_HAS_ACTIVE_BOOKING")
                db.execute("UPDATE slots SET status='CLOSED' WHERE id=?", (slot_id,))
            return {"id": slot_id, "status": "CLOSED"}

    def client(self, actor):
        client = self.app.test_client()
        with client.session_transaction() as s:
            s.update(user_id=actor, csrf_token="test-token")
        return client

    def post(self, actor, url, payload=None):
        return self.client(actor).post(url, json=payload or {}, headers=TOKEN)

    def submit(self, actor=1, slot=21):
        return self.post(actor, CREATE, {"slot_id": slot})

    def rows(self, sql):
        with closing(connect(self.path)) as db:
            return [tuple(row) for row in db.execute(sql)]

    def state(self):
        return self.rows("SELECT id,slot_id,student_id,status,updated_by_user_id "
                         "FROM bookings ORDER BY id")

    def reason(self, slot=21):
        with closing(connect(self.path)) as db:
            return slot_unavailable_reason(db, slot, self.now)

    def error(self, response, status, code):
        self.assertEqual(response.status_code, status)
        self.assertEqual(set(response.json), {"error"})
        self.assertEqual(set(response.json["error"]), {"code", "message"})
        self.assertEqual(response.json["error"]["code"], code)
        self.assertTrue(response.cache_control.no_store)

    def success(self, response, status, data):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.json, {"data": data})
        self.assertTrue(response.cache_control.no_store)

    def race(self, first_call, second_call, leader=None):
        start = Barrier(2, timeout=5)
        first_locked, second_entering = Event(), Event()

        def before_writes(db, actor):
            start.wait()
            if leader is None:
                return
            if actor == leader:
                def clock_with_lock():
                    first_locked.set()
                    if not second_entering.wait(5):
                        raise RuntimeError("第二个连接未尝试写入")
                    return self.now
                db.create_function("unixepoch", 0, clock_with_lock)
            else:
                if not first_locked.wait(5):
                    raise RuntimeError("第一个连接未获得写锁")
                def observe(sql):
                    if sql == "BEGIN IMMEDIATE":
                        second_entering.set()
                db.set_trace_callback(observe)

        self.on_open = before_writes
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                a = pool.submit(first_call)
                b = pool.submit(second_call)
                return a.result(timeout=10), b.result(timeout=10)
        finally:
            self.on_open = None

    def test_registration_uses_host_database_and_request_cleanup(self):
        app = Flask(__name__)
        app.config.update(TESTING=True, SECRET_KEY="test", DATABASE=self.path)
        init_app(app)
        with closing(connect(self.path)) as db:
            db.execute("UPDATE slots SET starts_at=4102444800, ends_at=4102448400")
        with app.app_context():
            db = get_db()
            self.assertIs(db, get_db())
            self.assertEqual(db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            self.assertTrue(db.autocommit)
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")
        client = app.test_client()
        with client.session_transaction() as s:
            s.update(user_id=1, csrf_token="test-token")
        self.success(client.post(CREATE, json={"slot_id": 21}, headers=TOKEN), 201,
                     {"id": 1, "slot_id": 21, "status": "PENDING"})
        self.success(client.post(CREATE + "/1/cancel", json={}, headers=TOKEN), 200,
                     {"id": 1, "slot_id": 21, "status": "CANCELLED"})
        self.assertEqual(self.state(), [(1, 21, 1, "CANCELLED", 1)])

    def test_same_slot_race(self):
        results = self.race(self.submit, lambda: self.submit(2))
        self.assertCountEqual([r.status_code for r in results], [201, 409])
        winner = 1 if results[0].status_code == 201 else 2
        loser_response = next(r for r in results if r.status_code == 409)
        self.error(loser_response, 409, "SLOT_OCCUPIED")
        self.assertEqual(self.state(), [(1, 21, winner, "PENDING", winner)])
        self.assertEqual(self.rows("SELECT status FROM slots WHERE id=21"), [("OPEN",)])

    def test_different_equipment_same_time(self):
        a, b = self.race(self.submit, lambda: self.submit(2, 22))
        self.assertEqual((a.status_code, b.status_code), (201, 201))
        self.assertEqual(self.rows("SELECT slot_id,student_id,status FROM bookings ORDER BY slot_id"),
                         [(21, 1, "PENDING"), (22, 2, "PENDING")])

    def check_close_race(self, leader):
        a, b = self.race(self.submit, lambda: self.post(3, "/api/admin/slots/21/close"), leader)
        if leader == 1:
            self.assertEqual(a.status_code, 201)
            self.error(b, 409, "SLOT_HAS_ACTIVE_BOOKING")
            self.assertEqual(self.state(), [(1, 21, 1, "PENDING", 1)])
            self.assertEqual(self.reason(), "SLOT_OCCUPIED")
            self.assertEqual(self.rows("SELECT status FROM slots WHERE id=21"), [("OPEN",)])
        else:
            self.error(a, 409, "SLOT_CLOSED")
            self.assertEqual(b.status_code, 200)
            self.assertEqual(self.state(), [])
            self.assertEqual(self.reason(), "SLOT_CLOSED")

    def test_booking_before_close(self):
        self.check_close_race(1)

    def test_close_before_booking(self):
        self.check_close_race(3)

    def check_transition_race(self, leader):
        self.assertEqual(self.submit().status_code, 201)
        approve = lambda: self.post(3, "/api/admin/bookings/1/approve")
        cancel = lambda: self.post(1, CREATE + "/1/cancel")
        a, b = self.race(approve, cancel, leader)
        success, conflict = (a, b) if leader == 3 else (b, a)
        status = "APPROVED" if leader == 3 else "CANCELLED"
        self.success(success, 200, {"id": 1, "slot_id": 21, "status": status})
        self.error(conflict, 409, "BOOKING_STATE_CONFLICT")
        self.assertEqual(self.state(), [(1, 21, 1, status, leader)])
        self.assertEqual(self.reason(), "SLOT_OCCUPIED" if leader == 3 else None)

    def test_approval_before_student_cancel(self):
        self.check_transition_race(3)

    def test_student_cancel_before_approval(self):
        self.check_transition_race(1)

    def test_admin_rejects_pending_and_releases_slot(self):
        self.assertEqual(self.submit().status_code, 201)
        reject = "/api/admin/bookings/1/reject"
        self.error(self.post(1, reject), 403, "FORBIDDEN")
        self.assertEqual(self.reason(), "SLOT_OCCUPIED")
        self.success(self.post(3, reject), 200,
                     {"id": 1, "slot_id": 21, "status": "REJECTED"})
        self.assertIsNone(self.reason())
        self.error(self.post(3, reject), 409, "BOOKING_STATE_CONFLICT")
        self.assertEqual(self.submit(2).status_code, 201)
        self.assertEqual(self.state(), [(1, 21, 1, "REJECTED", 3), (2, 21, 2, "PENDING", 2)])

    def test_rejection_cannot_override_an_approval(self):
        self.assertEqual(self.submit().status_code, 201)
        self.assertEqual(self.post(3, "/api/admin/bookings/1/approve").status_code, 200)
        self.error(self.post(3, "/api/admin/bookings/1/reject"), 409,
                   "BOOKING_STATE_CONFLICT")
        self.assertEqual(self.state(), [(1, 21, 1, "APPROVED", 3)])
        self.assertEqual(self.reason(), "SLOT_OCCUPIED")

    def test_old_cancel_replay_after_rebooking(self):
        self.assertIsNone(self.reason())
        self.assertEqual(self.submit().status_code, 201)
        self.assertEqual(self.post(1, CREATE + "/1/cancel").status_code, 200)
        self.assertIsNone(self.reason())
        self.assertEqual(self.submit(2).status_code, 201)
        self.error(self.post(1, CREATE + "/1/cancel"), 409, "BOOKING_STATE_CONFLICT")
        self.error(self.submit(4), 409, "SLOT_OCCUPIED")
        self.assertEqual(self.state(), [(1, 21, 1, "CANCELLED", 1), (2, 21, 2, "PENDING", 2)])

    def test_permissions_and_csrf_precede_parsing_and_writes(self):
        client = self.app.test_client()
        self.error(client.post(CREATE), 401, "UNAUTHENTICATED")
        self.error(self.client(99).post(CREATE), 401, "UNAUTHENTICATED")
        self.error(self.client(3).post(CREATE), 403, "FORBIDDEN")
        self.error(self.client(1).post(CREATE), 403, "CSRF_INVALID")
        self.error(self.client(1).post(CREATE, json={"slot_id": 21},
                                      headers={"X-CSRF-Token": "wrong-token"}),
                   403, "CSRF_INVALID")
        self.assertEqual(self.state(), [])
        self.assertEqual(self.submit().status_code, 201)
        other = self.client(2)
        with other.session_transaction() as s:
            s["role"] = "ADMIN"
        self.error(other.post("/api/admin/bookings/1/approve", json={}, headers=TOKEN),
                   403, "FORBIDDEN")
        self.error(self.post(2, CREATE + "/1/cancel"), 403, "FORBIDDEN")
        self.assertEqual(self.state(), [(1, 21, 1, "PENDING", 1)])
        self.assertEqual(self.post(3, "/api/admin/bookings/1/approve").status_code, 200)
        self.error(self.post(1, "/api/admin/bookings/1/cancel"), 403, "FORBIDDEN")
        self.error(self.post(1, CREATE + "/1/cancel"), 409, "BOOKING_STATE_CONFLICT")
        self.error(self.post(3, "/api/admin/slots/21/close"), 409, "SLOT_HAS_ACTIVE_BOOKING")
        self.assertEqual(self.state(), [(1, 21, 1, "APPROVED", 3)])

    def test_input_and_missing_resources(self):
        client = self.client(1)
        self.error(client.post(CREATE, data="{}", headers=TOKEN), 415, "UNSUPPORTED_MEDIA_TYPE")
        self.error(client.post(CREATE, data="[", content_type="application/json", headers=TOKEN),
                   400, "INVALID_JSON")
        for payload in [[], {}, {"slot_id": True}, {"slot_id": 1.5}, {"slot_id": "21"},
                        {"slot_id": 2**63}, {"slot_id": 21, "student_id": 2}]:
            with self.subTest(payload=payload):
                self.error(client.post(CREATE, json=payload, headers=TOKEN), 422, "VALIDATION_ERROR")
        for value in ["0", "-1", "no", "9"*25]:
            self.error(self.post(1, f"{CREATE}/{value}/cancel"), 422, "VALIDATION_ERROR")
        self.error(self.post(1, CREATE + "/1/cancel", {"id": 2}), 422, "VALIDATION_ERROR")
        self.error(self.submit(slot=99), 404, "NOT_FOUND")
        self.error(self.post(1, CREATE + "/99/cancel"), 404, "NOT_FOUND")
        self.assertEqual(self.state(), [])

    def test_admin_cancel_boundaries_and_approval_cutoff(self):
        self.assertEqual(self.submit().status_code, 201)
        self.now = 199
        self.assertEqual(self.post(3, "/api/admin/bookings/1/cancel").status_code, 200)
        self.assertEqual(self.submit().status_code, 201)
        self.assertEqual(self.submit(slot=22).status_code, 201)
        self.assertEqual(self.post(3, "/api/admin/bookings/3/approve").status_code, 200)
        for instant in [200, 299]:
            self.now = instant
            self.error(self.submit(), 409, "SLOT_NOT_BOOKABLE")
            self.error(self.post(3, "/api/admin/bookings/2/approve"), 409, "BOOKING_TIME_CONFLICT")
            self.error(self.post(3, "/api/admin/bookings/2/cancel"), 409, "BOOKING_IN_PROGRESS")
            self.error(self.post(3, "/api/admin/bookings/3/cancel"), 409, "BOOKING_IN_PROGRESS")
            self.error(self.post(3, "/api/admin/bookings/1/approve"), 409, "BOOKING_STATE_CONFLICT")
        self.now = 300
        self.assertEqual(self.post(3, "/api/admin/bookings/3/cancel").status_code, 200)
        self.assertEqual(self.post(3, "/api/admin/bookings/2/cancel").status_code, 200)
        self.assertEqual(self.reason(), "SLOT_NOT_BOOKABLE")
        self.assertEqual(self.rows("SELECT status,updated_at,updated_by_user_id FROM bookings ORDER BY id"),
                         [("CANCELLED", 199, 3), ("CANCELLED", 300, 3), ("CANCELLED", 300, 3)])

    def test_oversized_request_preserves_host_limit(self):
        self.app.config["MAX_CONTENT_LENGTH"] = 5
        self.error(self.submit(), 413, "PAYLOAD_TOO_LARGE")
        self.assertEqual(self.state(), [])

    def test_slot_reason_reads_one_snapshot(self):
        self.assertEqual(self.submit().status_code, 201)
        with closing(connect(self.path)) as db:
            statements = []
            db.set_trace_callback(statements.append)
            self.assertEqual(slot_unavailable_reason(db, 21, self.now), "SLOT_OCCUPIED")
            self.assertEqual(len(statements), 1)

    def test_owner_can_cancel_pending_at_start(self):
        self.assertEqual(self.submit().status_code, 201)
        self.now = 200
        self.success(self.post(1, CREATE + "/1/cancel"), 200,
                     {"id": 1, "slot_id": 21, "status": "CANCELLED"})
        self.assertEqual(self.state(), [(1, 21, 1, "CANCELLED", 1)])
        self.assertEqual(self.reason(), "SLOT_NOT_BOOKABLE")

    def test_write_lock_timeout_and_retry(self):
        self.timeout = 0.05
        with closing(connect(self.path)) as holder:
            holder.execute("BEGIN IMMEDIATE")
            self.error(self.submit(), 503, "DB_BUSY")
            self.assertEqual(self.state(), [])
            holder.execute("ROLLBACK")
        self.assertEqual(self.submit().status_code, 201)

    def test_admin_can_cancel_approved_before_start(self):
        self.assertEqual(self.submit().status_code, 201)
        self.assertEqual(self.post(3, "/api/admin/bookings/1/approve").status_code, 200)
        self.assertEqual(self.post(3, "/api/admin/bookings/1/cancel").status_code, 200)
        self.assertEqual(self.state(), [(1, 21, 1, "CANCELLED", 3)])
        self.assertIsNone(self.reason())

    def test_stale_admin_cancel_preserves_rebooked_occupancy(self):
        self.success(self.submit(), 201, {"id": 1, "slot_id": 21, "status": "PENDING"})
        self.assertEqual(self.post(3, "/api/admin/bookings/1/approve").status_code, 200)
        old_cancel = "/api/admin/bookings/1/cancel"
        self.success(self.post(3, old_cancel), 200,
                     {"id": 1, "slot_id": 21, "status": "CANCELLED"})
        self.success(self.submit(2), 201, {"id": 2, "slot_id": 21, "status": "PENDING"})

        self.error(self.post(3, old_cancel), 409, "BOOKING_STATE_CONFLICT")
        self.error(self.submit(4), 409, "SLOT_OCCUPIED")
        self.assertEqual(self.state(), [(1, 21, 1, "CANCELLED", 3), (2, 21, 2, "PENDING", 2)])

    def test_partial_index_prevents_second_active_row(self):
        self.assertEqual(self.submit().status_code, 201)
        with closing(connect(self.path)) as db:
            for status in ("PENDING", "APPROVED"):
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.execute(
                        """INSERT INTO bookings
                           (slot_id, student_id, status, created_at, updated_at, updated_by_user_id)
                           VALUES (21, 2, ?, 100, 100, 2)""", (status,))
                self.assertEqual(caught.exception.sqlite_errorcode, sqlite3.SQLITE_CONSTRAINT_UNIQUE)
        self.assertEqual(self.state(), [(1, 21, 1, "PENDING", 1)])

    def test_commit_timeout_rolls_back(self):
        self.timeout = 0.05
        with closing(connect(self.path)) as reader:
            reader.execute("BEGIN")
            reader.execute("SELECT id FROM slots").fetchall()
            self.error(self.submit(), 503, "DB_BUSY")
            reader.execute("ROLLBACK")
        self.assertEqual(self.state(), [])
        self.assertEqual(self.submit().status_code, 201)

    def while_request_waits_for_lock(self, call, change):
        entering = Event()
        self.on_open = lambda db, actor: db.set_trace_callback(
            lambda sql: entering.set() if sql == "BEGIN IMMEDIATE" else None)
        with closing(connect(self.path)) as holder, ThreadPoolExecutor(max_workers=1) as pool:
            holder.execute("BEGIN IMMEDIATE")
            request = pool.submit(call)
            self.assertTrue(entering.wait(5))
            change(holder)
            holder.execute("COMMIT")
            return request.result(timeout=5)

    def test_clock_sampled_after_write_lock(self):
        self.now = 199
        def advance_clock(_holder):
            self.now = 200
        result = self.while_request_waits_for_lock(self.submit, advance_clock)
        self.error(result, 409, "SLOT_NOT_BOOKABLE")
        self.assertEqual(self.state(), [])

    def test_create_checks_role_after_write_lock(self):
        result = self.while_request_waits_for_lock(
            self.submit, lambda db: db.execute("UPDATE users SET role='ADMIN' WHERE id=1"))
        self.error(result, 403, "FORBIDDEN")
        self.assertEqual(self.state(), [])

    def test_approval_checks_role_after_write_lock(self):
        self.assertEqual(self.submit().status_code, 201)
        result = self.while_request_waits_for_lock(
            lambda: self.post(3, "/api/admin/bookings/1/approve"),
            lambda db: db.execute("UPDATE users SET role='STUDENT' WHERE id=3"))
        self.error(result, 403, "FORBIDDEN")
        self.assertEqual(self.state(), [(1, 21, 1, "PENDING", 1)])

    def test_unrelated_integrity_error_is_internal(self):
        with closing(connect(self.path)) as db:
            db.executescript("""CREATE TRIGGER reject BEFORE INSERT ON bookings BEGIN
                                  SELECT RAISE(ABORT, 'fixture detail');
                                END;""")
        with self.assertLogs(self.app.logger, "ERROR"):
            result = self.submit()
        self.error(result, 500, "INTERNAL_ERROR")
        self.assertNotIn("fixture detail", result.get_data(as_text=True))
        self.assertEqual(self.state(), [])
