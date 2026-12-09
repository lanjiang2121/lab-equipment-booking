"""故事 3.6 整站权限验收：学生会话直访管理入口与越权取消。"""

import tempfile
import unittest
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import create_app
from booking.db import connect, get_db


START = datetime(2030, 1, 1, 6, tzinfo=UTC)
PASSWORD = "permission-password"


def iso(moment):
    return moment.isoformat(timespec="seconds").replace("+00:00", "Z")


class PermissionAcceptanceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "booking.sqlite3"
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-only", "DATABASE": self.database})
        result = self.app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.now = int((START - timedelta(hours=1)).timestamp())

        @self.app.before_request
        def test_clock():
            get_db().create_function("unixepoch", 0, lambda: self.now)

        password_hash = generate_password_hash(PASSWORD)
        with closing(connect(self.database)) as db:
            db.executemany(
                "INSERT INTO users (id, username, password_hash, role) VALUES (?, ?, ?, ?)",
                [(1, "admin", password_hash, "ADMIN"), (2, "jia", password_hash, "STUDENT"),
                 (3, "yi", password_hash, "STUDENT")],
            )

    def login(self, username):
        client = self.app.test_client()
        client.get("/login")
        with client.session_transaction() as stored:
            token = stored["csrf_token"]
        response = client.post("/login", data={"username": username, "password": PASSWORD, "csrf_token": token})
        self.assertEqual(response.status_code, 303, response.get_data(as_text=True))
        with client.session_transaction() as stored:
            return client, stored["csrf_token"]

    def post(self, client, token, url, payload=None):
        return client.post(url, json=payload or {}, headers={"X-CSRF-Token": token})

    def open_slot(self, admin, token, offset_hours):
        start = START + timedelta(hours=offset_hours)
        response = self.post(
            admin, token, "/api/admin/equipment/1/slots",
            {"starts_at": iso(start), "ends_at": iso(start + timedelta(hours=1))},
        )
        self.assertEqual(response.status_code, 201, response.get_data(as_text=True))
        return response.get_json()["data"]["id"]

    def seed_equipment(self, admin, token):
        response = self.post(admin, token, "/api/admin/equipment", {"name": "样例相机"})
        self.assertEqual(response.status_code, 201)
        return response.get_json()["data"]["id"]

    def snapshot(self):
        with closing(connect(self.database)) as db:
            return (
                [tuple(row) for row in db.execute("SELECT id, status FROM slots ORDER BY id")],
                [tuple(row) for row in db.execute(
                    "SELECT id, slot_id, student_id, status FROM bookings ORDER BY id")],
                [tuple(row) for row in db.execute("SELECT id, name FROM equipment ORDER BY id")],
            )

    def assert_forbidden(self, response):
        self.assertEqual(response.status_code, 403, response.get_data(as_text=True))
        self.assertEqual(set(response.get_json()), {"error"})
        self.assertEqual(set(response.get_json()["error"]), {"code", "message"})
        self.assertEqual(response.get_json()["error"]["code"], "FORBIDDEN")

    def bookable_ids(self, client, equipment_id=1):
        return [item["id"] for item in client.get(f"/api/equipment/{equipment_id}/slots").get_json()["data"]["items"]]

    def db_status(self, booking_id):
        with closing(connect(self.database)) as db:
            return db.execute("SELECT status FROM bookings WHERE id = ?", (booking_id,)).fetchone()[0]

    def active_count(self, slot_id):
        with closing(connect(self.database)) as db:
            return db.execute(
                "SELECT COUNT(*) FROM bookings WHERE slot_id = ? AND status IN ('PENDING','APPROVED')",
                (slot_id,),
            ).fetchone()[0]

    # ---------- 断言 1：学生会话直访全部管理入口 ----------

    def test_01_student_is_refused_by_every_admin_entrypoint(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        equipment_id = self.seed_equipment(admin, admin_token)
        slot_id = self.open_slot(admin, admin_token, 1)
        booking_id = self.post(jia, jia_token, "/api/bookings", {"slot_id": slot_id}).get_json()["data"]["id"]
        before = self.snapshot()

        attempts = [
            ("POST", "/api/admin/equipment", {"name": "越权器材"}),
            ("POST", f"/api/admin/equipment/{equipment_id}/slots",
             {"starts_at": iso(START + timedelta(hours=5)), "ends_at": iso(START + timedelta(hours=6))}),
            ("POST", f"/api/admin/slots/{slot_id}/close", {}),
            ("GET", "/api/admin/slots", None),
            ("GET", "/api/admin/bookings", None),
            ("POST", f"/api/admin/bookings/{booking_id}/approve", {}),
            ("POST", f"/api/admin/bookings/{booking_id}/reject", {}),
            ("POST", f"/api/admin/bookings/{booking_id}/cancel", {}),
        ]
        for method, url, payload in attempts:
            with self.subTest(url=url):
                if method == "GET":
                    self.assert_forbidden(jia.get(url))
                else:
                    self.assert_forbidden(self.post(jia, jia_token, url, payload))

        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.db_status(booking_id), "PENDING")
        self.assertEqual(self.active_count(slot_id), 1)

    # ---------- 断言 2：甲已通过，直访管理页与管理员取消 ----------

    def test_02_student_cannot_reach_admin_schedule_or_admin_cancel(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        yi, yi_token = self.login("yi")
        self.seed_equipment(admin, admin_token)
        jia_slot = self.open_slot(admin, admin_token, 1)
        yi_slot = self.open_slot(admin, admin_token, 2)

        jia_booking = self.post(jia, jia_token, "/api/bookings", {"slot_id": jia_slot}).get_json()["data"]["id"]
        yi_booking = self.post(yi, yi_token, "/api/bookings", {"slot_id": yi_slot}).get_json()["data"]["id"]
        self.assertEqual(self.post(admin, admin_token, f"/api/admin/bookings/{jia_booking}/approve").status_code, 200)

        page = jia.get("/admin/bookings")
        self.assertEqual(page.status_code, 403)
        body = page.get_data(as_text=True)
        self.assertIn("没有访问此页面的权限", body)
        self.assertNotIn("yi", body)
        self.assertNotIn("待审批", body)
        self.assertNotIn("已通过", body)

        self.assert_forbidden(self.post(jia, jia_token, f"/api/admin/bookings/{jia_booking}/cancel"))

        self.assertEqual(self.db_status(jia_booking), "APPROVED")
        self.assertEqual(self.active_count(jia_slot), 1)
        self.assertNotIn(jia_slot, self.bookable_ids(jia))

    # ---------- 断言 3：乙取消甲的待审批 ----------

    def test_03_student_cannot_cancel_someone_elses_pending_booking(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        yi, yi_token = self.login("yi")
        self.seed_equipment(admin, admin_token)
        slot_id = self.open_slot(admin, admin_token, 1)

        booking_id = self.post(jia, jia_token, "/api/bookings", {"slot_id": slot_id}).get_json()["data"]["id"]
        self.assert_forbidden(self.post(yi, yi_token, f"/api/bookings/{booking_id}/cancel"))

        self.assertEqual(self.db_status(booking_id), "PENDING")
        self.assertEqual(self.active_count(slot_id), 1)
        self.assertNotIn(slot_id, self.bookable_ids(yi))

    # ---------- 断言 4：本人取消已通过 ----------

    def test_04_student_cannot_cancel_own_approved_booking(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        self.seed_equipment(admin, admin_token)
        slot_id = self.open_slot(admin, admin_token, 1)

        booking_id = self.post(jia, jia_token, "/api/bookings", {"slot_id": slot_id}).get_json()["data"]["id"]
        self.assertEqual(self.post(admin, admin_token, f"/api/admin/bookings/{booking_id}/approve").status_code, 200)

        response = self.post(jia, jia_token, f"/api/bookings/{booking_id}/cancel")
        self.assertEqual(response.status_code, 409, response.get_data(as_text=True))
        self.assertEqual(response.get_json()["error"]["code"], "BOOKING_STATE_CONFLICT")

        self.assertEqual(self.db_status(booking_id), "APPROVED")
        self.assertEqual(self.active_count(slot_id), 1)
        self.assertNotIn(slot_id, self.bookable_ids(jia))