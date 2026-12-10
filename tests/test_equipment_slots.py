"""在正式库结构上验证器材页面、JSON 和读快照。"""

import re
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from flask import before_render_template, request

from app import create_app
from booking import service as booking_service
from booking.db import connect, get_db


class EquipmentSlotTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "booking.sqlite3"
        self.app = create_app(
            {"TESTING": True, "SECRET_KEY": "test-session-key", "DATABASE": self.database}
        )
        result = self.app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)
        with closing(connect(self.database)) as db:
            db.executescript("""
                INSERT INTO users VALUES (1, 'student', 'fixture', 'STUDENT'),
                                         (2, 'admin', 'fixture', 'ADMIN');
                INSERT INTO equipment VALUES (1, '样例相机', '镜头 & 脚架', 0),
                                             (2, '光谱仪', '', 0);
            """)

        self.now = 1700000000
        self.clock_reads = 0

        def clock():
            self.clock_reads += 1
            return self.now

        @self.app.before_request
        def use_fixed_clock():
            db = get_db()
            db.create_function("unixepoch", 0, clock)
            db.execute("PRAGMA reverse_unordered_selects = ON")

    def client(self, user_id=1):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session.update(user_id=user_id, csrf_token="test-token")
        return client

    def add_slots(self, *slots):
        with closing(connect(self.database)) as db:
            db.executemany(
                "INSERT INTO slots VALUES (?, ?, ?, ?, ?, 0)",
                [
                    (slot_id, equipment_id, self.now + offset, self.now + offset + 20, status)
                    for slot_id, equipment_id, offset, status in slots
                ],
            )

    def add_bookings(self, db, *bookings):
        db.executemany(
            """INSERT INTO bookings (slot_id, student_id, status, created_at, updated_at, updated_by_user_id)
               VALUES (?, 1, ?, 0, 0, 1)""",
            bookings,
        )

    def assert_routes_show(self, client, expected_ids, equipment_id=1):
        api = client.get(f"/api/equipment/{equipment_id}/slots")
        self.assertEqual(api.status_code, 200)
        self.assertTrue(api.cache_control.no_store)
        items = api.json["data"]["items"]
        self.assertEqual([item["id"] for item in items], expected_ids)
        page = client.get(f"/equipment/{equipment_id}")
        self.assertEqual(page.status_code, 200)
        self.assertTrue(page.cache_control.no_store)
        self.assertEqual(
            re.findall(r'data-slot-id="([0-9]+)"', page.text),
            [str(slot_id) for slot_id in expected_ids],
        )
        return items, page.text

    def test_lists_only_available_slots_in_stable_order_for_both_roles(self):
        self.add_slots(
            (4, 1, 61, "OPEN"), (2, 1, 61, "OPEN"), (9, 1, 1, "OPEN"),
            (3, 1, 0, "OPEN"), (5, 1, -1, "OPEN"), (6, 1, 31, "CLOSED"),
            (7, 1, 91, "OPEN"), (8, 1, 121, "OPEN"), (1, 2, 1, "OPEN"),
        )
        with closing(connect(self.database)) as db:
            self.add_bookings(db, (7, "PENDING"), (8, "APPROVED"))

        for user_id in (1, 2):
            with self.subTest(user_id=user_id):
                client = self.client(user_id)
                self.assertIn('href="/equipment/1"', client.get("/equipment").text)
                items, page = self.assert_routes_show(client, [9, 2, 4])
                self.assertEqual(items[0], {
                    "id": 9,
                    "equipment_id": 1,
                    "starts_at": "2023-11-14T22:13:21Z",
                    "ends_at": "2023-11-14T22:13:41Z",
                    "status": "OPEN",
                    "is_bookable": True,
                })
                self.assertTrue(all(item["is_bookable"] is True for item in items))
                self.assertTrue(all(item["status"] == "OPEN" for item in items))
                self.assertIn("样例相机", page)
                self.assertIn("镜头 &amp; 脚架", page)
                self.assertIn("2023-11-15 06:13:21+08:00", page)

    def test_refresh_picks_up_cancelled_and_rejected_bookings(self):
        self.add_slots((11, 1, 10, "OPEN"), (12, 1, 40, "OPEN"))
        client = self.client()
        with closing(connect(self.database)) as db:
            self.add_bookings(db, (11, "PENDING"), (12, "PENDING"))
            _, page = self.assert_routes_show(client, [])
            self.assertIn("暂无可约时段", page)

            db.execute("UPDATE bookings SET status = 'CANCELLED' WHERE slot_id = 11")
            db.execute("UPDATE bookings SET status = 'REJECTED' WHERE slot_id = 12")
            self.assert_routes_show(client, [11, 12])

            self.add_bookings(db, (11, "APPROVED"))
            self.assert_routes_show(client, [12])

    def test_empty_equipment_missing_equipment_and_invalid_id(self):
        client = self.client()
        _, page = self.assert_routes_show(client, [], equipment_id=2)
        self.assertIn("暂无可约时段", page)
        missing = client.get("/api/equipment/99/slots")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json["error"]["code"], "NOT_FOUND")
        page = client.get("/equipment/99")
        self.assertEqual(page.status_code, 404)
        self.assertIn("找不到器材", page.text)
        invalid = client.get("/api/equipment/9223372036854775808/slots")
        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(invalid.json["error"]["code"], "VALIDATION_ERROR")

    def test_requires_login_and_returns_json_for_wrong_method(self):
        client = self.app.test_client()
        page = client.get("/equipment/1")
        self.assertEqual(page.status_code, 302)
        self.assertEqual(page.location, "/login")
        api = client.get("/api/equipment/1/slots")
        self.assertEqual(api.status_code, 401)
        self.assertEqual(api.json["error"]["code"], "UNAUTHENTICATED")
        wrong_method = client.post("/api/equipment/1/slots")
        self.assertEqual(wrong_method.status_code, 405)
        self.assertIn("GET", wrong_method.allow)
        self.assertEqual(wrong_method.json["error"]["code"], "METHOD_NOT_ALLOWED")

    def test_renders_last_year_in_utc_and_ignores_unrepresentable_legacy_time(self):
        with closing(connect(self.database)) as db:
            db.executescript("""
                INSERT INTO slots VALUES
                    (31, 1, unixepoch('9999-12-31T15:59:59Z'),
                            unixepoch('9999-12-31T16:00:00Z'), 'OPEN', 0),
                    (32, 1, 253402300799, 253402300800, 'OPEN', 0);
            """)
        items, page = self.assert_routes_show(self.client(), [31])
        self.assertEqual(items[0]["starts_at"], "9999-12-31T15:59:59Z")
        self.assertEqual(items[0]["ends_at"], "9999-12-31T16:00:00Z")
        self.assertIn(">9999-12-31T15:59:59Z</time>", page)
        self.assertIn(">9999-12-31T16:00:00Z</time>", page)

    def test_same_snapshot_clock_and_connection_survive_a_concurrent_commit(self):
        client = self.client()
        self.add_slots((10, 1, 10, "OPEN"), (20, 1, 40, "OPEN"), (30, 1, -1, "OPEN"))
        inspected = []
        original = booking_service.slot_unavailable_reason
        original_response = self.app.json.response

        def serialize(*args, **kwargs):
            self.assertFalse(get_db().in_transaction)
            return original_response(*args, **kwargs)

        def before_render(sender, template, context):
            self.assertFalse(get_db().in_transaction)

        with closing(connect(self.database)) as writer:
            journal_mode = writer.execute("PRAGMA journal_mode = WAL").fetchone()[0]
            self.assertEqual(journal_mode, "wal")

            def inspect(db, slot_id, now_utc):
                self.assertIs(db, get_db())
                self.assertTrue(db.in_transaction)
                self.assertEqual(now_utc, self.now)
                inspected.append((request.path, slot_id))
                if len(inspected) == 1:
                    self.add_bookings(writer, (20, "PENDING"))
                return original(db, slot_id, now_utc)

            with patch.object(booking_service, "slot_unavailable_reason", side_effect=inspect):
                with patch.object(self.app.json, "response", side_effect=serialize) as provider:
                    response = client.get("/api/equipment/1/slots")
                provider.assert_called_once()
                self.assertEqual(response.status_code, 200)
                self.assertEqual([item["id"] for item in response.json["data"]["items"]], [10, 20])
                self.assertEqual(self.clock_reads, 1)
                with before_render_template.connected_to(before_render, self.app):
                    page = client.get("/equipment/1")
                self.assertEqual(page.status_code, 200)
                self.assertIn('data-slot-id="10"', page.text)
                self.assertNotIn('data-slot-id="20"', page.text)
                self.assertEqual(self.clock_reads, 2)

        self.assertEqual(inspected, [
            ("/api/equipment/1/slots", 10), ("/api/equipment/1/slots", 20),
            ("/equipment/1", 10), ("/equipment/1", 20),
        ])
