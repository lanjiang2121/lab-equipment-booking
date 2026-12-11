"""验证「我的预约」的取消入口、归属与状态冲突（故事 3.2）。"""

import tempfile
import unittest
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from app import create_app
from booking.db import connect, get_db


PAGE = "/me/bookings"
CANCEL = "/api/bookings/{booking_id}/cancel"
START = int(datetime(2030, 1, 1, 6, tzinfo=UTC).timestamp())


class MyBookingCancelTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "booking.sqlite3"
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-only", "DATABASE": self.database})
        result = self.app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.now = START - 3600

        @self.app.before_request
        def test_clock():
            get_db().create_function("unixepoch", 0, lambda: self.now)

        with closing(connect(self.database)) as db:
            db.executescript(
                """
                INSERT INTO users VALUES
                    (1,'管理员','fixture','ADMIN'),(2,'学生甲','fixture','STUDENT'),
                    (3,'学生乙','fixture','STUDENT');
                INSERT INTO equipment VALUES (1,'样例相机','',0);
                """
            )
            db.executemany(
                "INSERT INTO slots VALUES (?, 1, ?, ?, 'OPEN', 0)",
                [
                    (21, START, START + 3600),
                    (22, START + 3600, START + 7200),
                    (23, START + 7200, START + 10800),
                    (24, START - 7200, START - 3600),
                ],
            )
            db.executescript(
                """
                INSERT INTO bookings VALUES
                    (51,21,2,'PENDING',0,0,2),
                    (52,22,2,'APPROVED',0,0,1),
                    (53,23,2,'REJECTED',0,0,1),
                    (54,24,3,'PENDING',0,0,3);
                """
            )

    def client(self, actor=None):
        client = self.app.test_client()
        if actor is not None:
            with client.session_transaction() as session:
                session.update(user_id=actor, csrf_token="test-csrf")
        return client

    def cancel(self, actor, booking_id, token="test-csrf"):
        headers = {} if token is None else {"X-CSRF-Token": token}
        return self.client(actor).post(CANCEL.format(booking_id=booking_id), json={}, headers=headers)

    def status_of(self, booking_id):
        with closing(connect(self.database)) as db:
            return db.execute("SELECT status FROM bookings WHERE id = ?", (booking_id,)).fetchone()[0]

    def test_page_offers_cancel_only_for_own_pending_rows(self):
        body = self.client(2).get(PAGE).get_data(as_text=True)
        self.assertEqual(body.count("data-cancel-url"), 1)
        self.assertIn('data-cancel-url="/api/bookings/51/cancel"', body)
        for other in (52, 53):
            self.assertNotIn(f'data-cancel-url="/api/bookings/{other}/cancel"', body)

    def test_owner_cancels_pending_and_page_shows_cancelled(self):
        response = self.cancel(2, 51)
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        body = response.get_json()["data"]
        self.assertEqual(body["id"], 51)
        self.assertEqual(body["status"], "CANCELLED")
        self.assertEqual(self.status_of(51), "CANCELLED")

        page = self.client(2).get(PAGE).get_data(as_text=True)
        self.assertNotIn('data-cancel-url="/api/bookings/51/cancel"', page)
        self.assertIn("已取消", page)

    def test_cancelling_an_approved_booking_is_a_state_conflict(self):
        response = self.cancel(2, 52)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()["error"]["code"], "BOOKING_STATE_CONFLICT")
        self.assertEqual(self.status_of(52), "APPROVED")

    def test_cancelling_a_rejected_booking_is_a_state_conflict(self):
        response = self.cancel(2, 53)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()["error"]["code"], "BOOKING_STATE_CONFLICT")
        self.assertEqual(self.status_of(53), "REJECTED")

    def test_cancelling_someone_elses_booking_is_forbidden(self):
        response = self.cancel(2, 54)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()["error"]["code"], "FORBIDDEN")
        self.assertEqual(self.status_of(54), "PENDING")

    def test_cancel_requires_a_valid_csrf_token(self):
        for token in (None, "wrong-token"):
            response = self.cancel(2, 51, token=token)
            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.get_json()["error"]["code"], "CSRF_INVALID")
        self.assertEqual(self.status_of(51), "PENDING")

    def test_cancel_requires_login(self):
        response = self.cancel(None, 51)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["error"]["code"], "UNAUTHENTICATED")
        self.assertEqual(self.status_of(51), "PENDING")

    def test_admin_cannot_use_the_student_cancel_endpoint(self):
        response = self.cancel(1, 51)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()["error"]["code"], "FORBIDDEN")
        self.assertEqual(self.status_of(51), "PENDING")

    def test_cancelling_a_missing_booking_returns_not_found(self):
        response = self.cancel(2, 9999)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error"]["code"], "NOT_FOUND")

    def test_cancel_response_is_not_cached(self):
        self.assertIn("no-store", self.cancel(2, 51).headers.get("Cache-Control", ""))
