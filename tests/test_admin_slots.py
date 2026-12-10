"""在正式 Flask 应用和临时 SQLite 库上验证 1.6。"""

import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier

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

        @self.app.before_request
        def set_clock():
            db = get_db()
            db.create_function("unixepoch", 0, lambda: NOW)
            if self.trace is not None:
                db.set_trace_callback(self.trace.append)

    def client(self, actor=1):
        client = self.app.test_client()
        if actor is not None:
            with client.session_transaction() as session:
                session.update(user_id=actor, csrf_token="test-csrf")
        return client

    def open(self, equipment=1, payload=WINDOW):
        return self.client().post(f"/api/admin/equipment/{equipment}/slots", json=payload, headers=TOKEN)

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
