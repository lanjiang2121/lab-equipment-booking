"""验证「我的预约」的会话隔离、状态展示与结束标记（故事 3.1）。"""

import tempfile
import unittest
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from app import create_app
from booking.db import connect, get_db


API = "/api/me/bookings"
PAGE = "/me/bookings"
START = int(datetime(2030, 1, 1, 6, tzinfo=UTC).timestamp())
FIELDS = {"id", "slot_id", "equipment_id", "equipment_name", "starts_at", "ends_at", "status", "is_ended"}


class MyBookingsTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "booking.sqlite3"
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-only", "DATABASE": self.database})
        result = self.app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.now = START - 1

        @self.app.before_request
        def test_clock():
            get_db().create_function("unixepoch", 0, lambda: self.now)

        with closing(connect(self.database)) as db:
            db.executescript(
                """
                INSERT INTO users VALUES
                    (1,'管理员','fixture','ADMIN'),(2,'学生甲','fixture','STUDENT'),
                    (3,'学生乙','fixture','STUDENT'),(4,'学生丙','fixture','STUDENT');
                INSERT INTO equipment VALUES (1,'样例相机','',0),(2,'光谱仪 <R&D>','',0);
                """
            )
            db.executemany(
                "INSERT INTO slots VALUES (?, ?, ?, ?, 'OPEN', 0)",
                [
                    (21, 1, START, START + 3600),
                    (22, 2, START + 3600, START + 7200),
                    (23, 1, START - 7200, START - 3600),
                    (24, 2, START + 7200, START + 10800),
                ],
            )
            db.executescript(
                """
                INSERT INTO bookings VALUES
                    (51,21,2,'PENDING',0,0,2),
                    (52,22,3,'APPROVED',0,0,1),
                    (53,23,2,'CANCELLED',0,0,2),
                    (54,24,2,'REJECTED',0,0,1),
                    (55,23,2,'APPROVED',0,0,1);
                """
            )

    def client(self, actor=None):
        client = self.app.test_client()
        if actor is not None:
            with client.session_transaction() as session:
                session.update(user_id=actor, csrf_token="test-csrf")
        return client

    def items(self, actor):
        response = self.client(actor).get(API)
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        items = response.get_json()["data"]["items"]
        for item in items:
            self.assertEqual(set(item), FIELDS)
        return items

    def test_api_returns_only_own_bookings_newest_first(self):
        self.assertEqual([item["id"] for item in self.items(2)], [55, 54, 53, 51])
        self.assertEqual([item["id"] for item in self.items(3)], [52])

    def test_status_is_returned_unchanged(self):
        statuses = {item["id"]: item["status"] for item in self.items(2)}
        self.assertEqual(
            statuses,
            {51: "PENDING", 53: "CANCELLED", 54: "REJECTED", 55: "APPROVED"},
        )

    def test_booking_in_progress_is_not_marked_ended(self):
        self.now = START + 1
        target = next(item for item in self.items(2) if item["id"] == 51)
        self.assertFalse(target["is_ended"])
        self.assertEqual(target["status"], "PENDING")

    def test_is_ended_flips_exactly_at_ends_at(self):
        ended_at = START - 3600
        self.now = ended_at - 1
        self.assertFalse(next(item for item in self.items(2) if item["id"] == 55)["is_ended"])

        self.now = ended_at
        target = next(item for item in self.items(2) if item["id"] == 55)
        self.assertTrue(target["is_ended"])
        self.assertEqual(target["status"], "APPROVED")

    def test_page_lists_four_states_and_escapes_equipment_name(self):
        body = self.client(2).get(PAGE).get_data(as_text=True)
        for label in ("待审批", "已通过", "已取消", "已驳回", "已结束"):
            self.assertIn(label, body)
        self.assertIn("光谱仪 &lt;R&amp;D&gt;", body)
        self.assertIn("样例相机", body)

    def test_other_student_never_sees_this_students_rows(self):
        body = self.client(3).get(PAGE).get_data(as_text=True)
        self.assertIn("光谱仪", body)
        self.assertNotIn("样例相机", body)

    def test_empty_list_and_empty_state(self):
        self.assertEqual(self.items(4), [])
        body = self.client(4).get(PAGE).get_data(as_text=True)
        self.assertIn("你还没有预约记录", body)

    def test_anonymous_is_rejected(self):
        api = self.client().get(API)
        self.assertEqual(api.status_code, 401)
        self.assertEqual(api.get_json()["error"]["code"], "UNAUTHENTICATED")

        page = self.client().get(PAGE)
        self.assertEqual(page.status_code, 302)
        self.assertTrue(page.headers["Location"].endswith("/login"))

    def test_admin_cannot_read_student_bookings(self):
        api = self.client(1).get(API)
        self.assertEqual(api.status_code, 403)
        self.assertEqual(api.get_json()["error"]["code"], "FORBIDDEN")
        self.assertEqual(self.client(1).get(PAGE).status_code, 403)

    def test_session_responses_are_not_cached(self):
        for response in (self.client(2).get(API), self.client(2).get(PAGE)):
            self.assertIn("no-store", response.headers.get("Cache-Control", ""))
