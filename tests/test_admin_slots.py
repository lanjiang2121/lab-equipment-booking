"""在正式 Flask 应用和临时 SQLite 库上验证时段管理。"""

import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier, Event

from flask import session

from app import create_app
from booking.db import connect, get_db


NOW = int(datetime(2030, 1, 1, 5, tzinfo=UTC).timestamp())
WINDOW = {"starts_at": "2030-01-01T14:00:00+08:00", "ends_at": "2030-01-01T15:00:00+08:00"}
TOKEN = {"X-CSRF-Token": "test-csrf"}
SCHEDULE = "/api/admin/slots"


class AdminSlotTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db_path = Path(folder.name) / "slots.sqlite3"
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-only", "DATABASE": self.db_path})
        initialized = self.app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(initialized.exit_code, 0, initialized.output)
        with closing(connect(self.db_path)) as db:
            db.executescript("""
                INSERT INTO users VALUES (1,'manager','fixture','ADMIN'),(2,'student','fixture','STUDENT');
                INSERT INTO equipment VALUES (1,'相机','',0),(2,'采集卡','',0);
            """)

        self.trace = None
        self.now = NOW
        self.on_connection = None

        @self.app.before_request
        def set_clock():
            db = get_db()
            db.create_function("unixepoch", 0, lambda: self.now)
            if self.trace is not None:
                db.set_trace_callback(self.trace.append)
            if self.on_connection is not None:
                self.on_connection(db, session.get("user_id"))

    def client(self, actor=1):
        client = self.app.test_client()
        if actor is not None:
            with client.session_transaction() as session:
                session.update(user_id=actor, csrf_token="test-csrf")
        return client

    def open(self, equipment=1, payload=WINDOW):
        return self.client().post(f"/api/admin/equipment/{equipment}/slots", json=payload, headers=TOKEN)

    def close(self, slot_id, actor=1, payload=None, headers=TOKEN):
        return self.client(actor).post(
            f"{SCHEDULE}/{slot_id}/close", json={} if payload is None else payload, headers=headers,
        )

    def submit(self, slot_id):
        return self.client(2).post("/api/bookings", json={"slot_id": slot_id}, headers=TOKEN)

    def schedule_snapshot(self):
        with closing(connect(self.db_path)) as db:
            slots = [tuple(row) for row in db.execute("SELECT * FROM slots ORDER BY id")]
            bookings = [tuple(row) for row in db.execute("SELECT * FROM bookings ORDER BY id")]
        return slots, bookings

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.json["error"]["code"], code)
        self.assertTrue(response.cache_control.no_store)

    def test_open_normalizes_utc_and_checks_overlap_inside_write_transaction(self):
        self.trace = []
        response = self.open()
        item = response.json["data"]
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.location, "/admin?equipment_id=1")
        self.assertEqual(item, {
            "id": item["id"], "equipment_id": 1, "starts_at": "2030-01-01T06:00:00Z",
            "ends_at": "2030-01-01T07:00:00Z", "status": "OPEN",
        })
        statements = [" ".join(sql.upper().split()) for sql in self.trace]
        lookup = next(i for i, sql in enumerate(statements) if "FROM SLOTS" in sql)
        insert = next(i for i, sql in enumerate(statements) if sql.startswith("INSERT INTO SLOTS"))
        self.assertLess(statements.index("BEGIN IMMEDIATE"), lookup)
        self.assertLess(lookup, insert)
        self.assertLess(insert, statements.index("COMMIT"))
        with closing(connect(self.db_path)) as db:
            row = db.execute("SELECT starts_at, ends_at, created_at FROM slots").fetchone()
            self.assertEqual(tuple(row), (NOW + 3600, NOW + 7200, NOW))

    def test_same_equipment_rejects_open_and_closed_overlap_and_allows_adjacency(self):
        first = self.open()
        self.assertEqual(first.status_code, 201)
        slot_id = first.json["data"]["id"]
        self.assert_error(self.open(), 409, "SLOT_OVERLAP")
        with closing(connect(self.db_path)) as db:
            db.execute("UPDATE slots SET status = 'CLOSED' WHERE id = ?", (slot_id,))

        partial = {"starts_at": "2030-01-01T14:30:00+08:00", "ends_at": "2030-01-01T15:30:00+08:00"}
        self.assert_error(self.open(payload=partial), 409, "SLOT_OVERLAP")
        adjacent = {"starts_at": WINDOW["ends_at"], "ends_at": "2030-01-01T16:00:00+08:00"}
        self.assertEqual(self.open(payload=adjacent).status_code, 201)
        self.assertEqual(self.open(equipment=2).status_code, 201)
        with closing(connect(self.db_path)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM slots").fetchone()[0], 3)
            row = db.execute("SELECT status, starts_at, ends_at FROM slots WHERE id = ?", (slot_id,)).fetchone()
            self.assertEqual(tuple(row), ("CLOSED", NOW + 3600, NOW + 7200))

    def test_invalid_time_or_equipment_keeps_schedule_empty(self):
        for starts_at, ends_at in (
            ("2030-01-01T14:00:00", WINDOW["ends_at"]),
            ("2030-01-01T14:00+08:00", WINDOW["ends_at"]),
            ("2030-01-01T14:00:00.1+08:00", WINDOW["ends_at"]),
            ("2030-01-01T14:00:00+07:60", WINDOW["ends_at"]),
            ("2030-02-31T05:00:00Z", WINDOW["ends_at"]),
            ("2030-01-01T05:00:00Z", WINDOW["ends_at"]),
            ("2030-01-01T04:59:59Z", WINDOW["ends_at"]),
            (WINDOW["starts_at"], WINDOW["starts_at"]),
            (WINDOW["ends_at"], WINDOW["starts_at"]),
        ):
            with self.subTest(starts=starts_at, ends=ends_at):
                response = self.open(payload={"starts_at": starts_at, "ends_at": ends_at})
                self.assert_error(response, 422, "VALIDATION_ERROR")
        self.assert_error(self.open(equipment="0"), 422, "VALIDATION_ERROR")
        self.assert_error(self.open(equipment=99), 404, "NOT_FOUND")
        self.assertEqual(self.client().get(SCHEDULE).json, {"data": {"items": []}})

    def test_schedule_filters_retains_closed_and_reflects_b_booking(self):
        open_id = self.open().json["data"]["id"]
        self.open(equipment=2)
        later = {"starts_at": WINDOW["ends_at"], "ends_at": "2030-01-01T16:00:00+08:00"}
        closed_id = self.open(payload=later).json["data"]["id"]
        with closing(connect(self.db_path)) as db:
            db.execute("UPDATE slots SET status = 'CLOSED' WHERE id = ?", (closed_id,))
        student = self.client(2)
        booking = student.post("/api/bookings", json={"slot_id": open_id}, headers=TOKEN)
        self.assertEqual(booking.status_code, 201)
        client = self.client()
        response = client.get(SCHEDULE, query_string={"equipment_id": 1})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cache_control.no_store)
        active, closed = response.json["data"]["items"]
        self.assertEqual((active["id"], active["status"]), (open_id, "OPEN"))
        self.assertIs(active["has_active_booking"], True)
        self.assertEqual((closed["id"], closed["status"]), (closed_id, "CLOSED"))
        self.assertIs(closed["has_active_booking"], False)
        self.assertEqual(len(client.get(SCHEDULE).json["data"]["items"]), 3)
        self.assertEqual(client.get(SCHEDULE + "?equipment_id=99").json, {"data": {"items": []}})
        page = client.get("/admin?equipment_id=1")
        self.assertIn('datetime="2030-01-01T06:00:00Z">2030-01-01 14:00:00+08:00', page.text)
        self.assertIn("已关闭", page.text)
        booking_id = booking.json["data"]["id"]
        self.assertEqual(student.post(f"/api/bookings/{booking_id}/cancel", json={}, headers=TOKEN).status_code, 200)
        active = client.get(SCHEDULE + "?equipment_id=1").json["data"]["items"][0]
        self.assertIs(active["has_active_booking"], False)

    def test_authorization_precedes_filter_and_request_parsing(self):
        url = "/api/admin/equipment/invalid/slots"
        for actor, status, code in ((None, 401, "UNAUTHENTICATED"), (2, 403, "FORBIDDEN")):
            client = self.client(actor)
            self.assert_error(client.get(SCHEDULE + "?equipment_id=invalid"), status, code)
            self.assert_error(client.post(url, json={}), status, code)
        client = self.client()
        self.assert_error(client.get(SCHEDULE + "?equipment_id=invalid"), 422, "VALIDATION_ERROR")
        self.assert_error(client.post(url, json={}), 403, "CSRF_INVALID")

    def test_unknown_dashboard_selection_does_not_fall_back_to_other_equipment(self):
        client = self.client()
        for equipment_id in ("99", "bad"):
            with self.subTest(equipment_id=equipment_id):
                response = client.get("/admin", query_string={"equipment_id": equipment_id})
                self.assertEqual(response.status_code, 200)
                self.assertIn("指定的器材不可用", response.text)
                self.assertNotIn('id="slot-form"', response.text)
        response = client.get("/admin?equipment_id=2")
        self.assertIn('action="/api/admin/equipment/2/slots"', response.text)
        self.assertIn('type="datetime-local" step="1"', response.text)

    def test_open_interval_uses_utc_for_both_display_values_when_local_date_overflows(self):
        window = {"starts_at": "9999-12-31T15:59:59Z", "ends_at": "9999-12-31T16:00:00Z"}
        response = self.open(payload=window)
        self.assertEqual(response.status_code, 201)
        page = self.client().get(response.location)
        self.assertIn('datetime="9999-12-31T15:59:59Z">9999-12-31T15:59:59Z', page.text)
        self.assertIn('datetime="9999-12-31T16:00:00Z">9999-12-31T16:00:00Z', page.text)

    def test_database_busy_prompts_admin_page_retry_with_503(self):
        @self.app.before_request
        def limit_wait():
            get_db().execute("PRAGMA busy_timeout = 5")

        client = self.client()
        with closing(connect(self.db_path)) as db:
            db.execute("BEGIN EXCLUSIVE")
            try:
                response = client.get("/admin?equipment_id=2")
                self.assertEqual(response.status_code, 503)
                self.assertTrue(response.cache_control.no_store)
                self.assertIn("数据库繁忙", response.text)
                self.assertIn('href="/admin?equipment_id=2"', response.text)
                self.assert_error(client.get(SCHEDULE), 503, "DB_BUSY")
            finally:
                db.execute("ROLLBACK")
        self.assertEqual(client.get("/admin?equipment_id=2").status_code, 200)

    def test_concurrent_open_of_same_window_commits_once(self):
        start = Barrier(2, timeout=5)

        def open_slot():
            start.wait()
            return self.open()

        with ThreadPoolExecutor(max_workers=2) as workers:
            futures = [workers.submit(open_slot) for _ in range(2)]
            responses = [future.result(timeout=10) for future in futures]
        self.assertCountEqual([response.status_code for response in responses], [201, 409])
        self.assert_error(next(response for response in responses if response.status_code == 409), 409, "SLOT_OVERLAP")
        self.assertEqual(len(self.client().get(SCHEDULE).json["data"]["items"]), 1)

    def test_close_keeps_slot_and_cancelled_or_rejected_history(self):
        unused = self.open().json["data"]["id"]
        used = self.open(equipment=2).json["data"]["id"]
        student = self.client(2)
        cancelled = self.submit(used).json["data"]["id"]
        self.assertEqual(student.post(f"/api/bookings/{cancelled}/cancel", json={}, headers=TOKEN).status_code, 200)
        rejected = self.submit(used).json["data"]["id"]
        admin = self.client()
        self.assertEqual(admin.post(f"/api/admin/bookings/{rejected}/reject", json={}, headers=TOKEN).status_code, 200)
        slots_before, history_before = self.schedule_snapshot()

        for equipment_id, slot_id in ((1, unused), (2, used)):
            with self.subTest(slot_id=slot_id):
                url = f"{SCHEDULE}/{slot_id}/close"
                self.assertIn(f'formaction="{url}"', admin.get(f"/admin?equipment_id={equipment_id}").text)
                closed = self.close(slot_id)
                self.assertEqual(closed.status_code, 200)
                self.assertTrue(closed.cache_control.no_store)
                self.assertEqual(closed.json, {"data": {"id": slot_id, "status": "CLOSED"}})
                slot = admin.get(SCHEDULE, query_string={"equipment_id": equipment_id}).json["data"]["items"][0]
                self.assertEqual((slot["id"], slot["status"], slot["has_active_booking"]), (slot_id, "CLOSED", False))
                page = admin.get(f"/admin?equipment_id={equipment_id}")
                self.assertIn("<td>已关闭</td>", page.text)
                self.assertNotIn(f'formaction="{url}"', page.text)
                self.assert_error(self.submit(slot_id), 409, "SLOT_CLOSED")

        slots_after, history_after = self.schedule_snapshot()
        self.assertEqual(history_after, history_before)
        self.assertEqual(slots_after, [row[:4] + ("CLOSED", row[5]) for row in slots_before])

    def test_active_bookings_prevent_closure_even_at_slot_end(self):
        admin = self.client()
        pending_slot = self.open().json["data"]["id"]
        approved_slot = self.open(equipment=2).json["data"]["id"]
        self.assertEqual(self.submit(pending_slot).status_code, 201)
        approved = self.submit(approved_slot).json["data"]["id"]
        self.assertEqual(admin.post(f"/api/admin/bookings/{approved}/approve", json={}, headers=TOKEN).status_code, 200)
        before = self.schedule_snapshot()
        for now in (NOW, NOW + 7200):
            self.now = now
            for equipment_id, slot_id in ((1, pending_slot), (2, approved_slot)):
                with self.subTest(now=now, slot_id=slot_id):
                    self.assert_error(self.close(slot_id), 409, "SLOT_HAS_ACTIVE_BOOKING")
                    html = admin.get(f"/admin?equipment_id={equipment_id}").text
                    self.assertNotIn(f'formaction="{SCHEDULE}/{slot_id}/close"', html)
                    self.assertEqual(self.schedule_snapshot(), before)

    def test_close_validates_role_request_and_slot_without_writing(self):
        slot_id = self.open().json["data"]["id"]
        before = self.schedule_snapshot()
        for actor, target, payload, headers, status, code in (
            (None, "invalid", {"extra": 1}, {}, 401, "UNAUTHENTICATED"),
            (2, "invalid", {"extra": 1}, {}, 403, "FORBIDDEN"),
            (1, slot_id, {}, {}, 403, "CSRF_INVALID"),
            (1, slot_id, {"extra": 1}, TOKEN, 422, "VALIDATION_ERROR"),
            (1, "invalid", {}, TOKEN, 422, "VALIDATION_ERROR"),
            (1, 999, {}, TOKEN, 404, "NOT_FOUND"),
        ):
            with self.subTest(code=code):
                self.assert_error(self.close(target, actor=actor, payload=payload, headers=headers), status, code)
                self.assertEqual(self.schedule_snapshot(), before)

    def test_close_lock_covers_status_occupancy_and_update_in_order(self):
        slot_id = self.open().json["data"]["id"]
        self.trace = []
        self.assertEqual(self.close(slot_id).status_code, 200)
        sql = [" ".join(statement.upper().split()) for statement in self.trace]
        start = sql.index("BEGIN IMMEDIATE")
        read_status = next(i for i, query in enumerate(sql) if query.startswith("SELECT STATUS FROM SLOTS"))
        check_active = next(i for i, query in enumerate(sql) if query.startswith("SELECT 1 FROM BOOKINGS"))
        update = next(i for i, query in enumerate(sql) if query.startswith("UPDATE SLOTS"))
        self.assertLess(start, read_status)
        self.assertLess(read_status, check_active)
        self.assertLess(check_active, update)
        self.assertLess(update, sql.index("COMMIT"))
        self.trace.clear()
        before = self.schedule_snapshot()
        self.assert_error(self.close(slot_id), 409, "SLOT_ALREADY_CLOSED")
        self.assertFalse(any("FROM BOOKINGS" in sql.upper() for sql in self.trace))
        self.assertEqual(self.schedule_snapshot(), before)

    def test_close_and_submit_race_in_both_write_lock_orders(self):
        for leader in (1, 2):
            with self.subTest(first_writer=leader):
                slot_id = self.open(equipment=leader).json["data"]["id"]
                leader_locked, follower_entering = Event(), Event()

                def coordinate(db, actor):
                    if actor == leader:
                        def clock_with_lock():
                            leader_locked.set()
                            if not follower_entering.wait(5):
                                raise RuntimeError("后到请求未尝试取得写锁")
                            return self.now

                        db.create_function("unixepoch", 0, clock_with_lock)
                    else:
                        def observe(sql):
                            if sql == "BEGIN IMMEDIATE":
                                follower_entering.set()

                        db.set_trace_callback(observe)

                self.on_connection = coordinate
                actions = {1: self.close, 2: self.submit}
                try:
                    with ThreadPoolExecutor(max_workers=2) as workers:
                        first = workers.submit(actions[leader], slot_id)
                        self.assertTrue(leader_locked.wait(5))
                        second = workers.submit(actions[3 - leader], slot_id)
                        winner, loser = first.result(timeout=10), second.result(timeout=10)
                finally:
                    self.on_connection = None

                rows = self.client().get(SCHEDULE, query_string={"equipment_id": leader}).json["data"]["items"]
                _, bookings = self.schedule_snapshot()
                statuses = [row[3] for row in bookings if row[1] == slot_id]
                if leader == 1:
                    self.assertEqual(winner.json, {"data": {"id": slot_id, "status": "CLOSED"}})
                    self.assertEqual(winner.status_code, 200)
                    self.assert_error(loser, 409, "SLOT_CLOSED")
                    self.assertEqual((rows[0]["status"], rows[0]["has_active_booking"], statuses), ("CLOSED", False, []))
                else:
                    self.assertEqual(winner.status_code, 201)
                    self.assertEqual(winner.json["data"]["status"], "PENDING")
                    self.assert_error(loser, 409, "SLOT_HAS_ACTIVE_BOOKING")
                    self.assertEqual((rows[0]["status"], rows[0]["has_active_booking"], statuses), ("OPEN", True, ["PENDING"]))
