"""故事 3.3 首次四模块联调：开放 → 查询 → 提交 → 我的预约 → 取消 → 重约。"""

import tempfile
import unittest
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import create_app
from booking.db import connect, get_db


START = datetime(2030, 1, 1, 6, tzinfo=UTC)  # 北京时间 14:00
PASSWORD = "integration-password"


def iso(moment):
    return moment.isoformat(timespec="seconds").replace("+00:00", "Z")


class FourModuleFlowTests(unittest.TestCase):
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
                [
                    (1, "admin", password_hash, "ADMIN"),
                    (2, "jia", password_hash, "STUDENT"),
                    (3, "yi", password_hash, "STUDENT"),
                ],
            )

    def login(self, username):
        client = self.app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        response = client.post(
            "/login",
            data={"username": username, "password": PASSWORD, "csrf_token": token},
        )
        self.assertEqual(response.status_code, 303, response.get_data(as_text=True))
        with client.session_transaction() as session:
            self.assertIn("user_id", session)
            return client, session["csrf_token"]

    def post_json(self, client, token, url, payload):
        return client.post(url, json=payload, headers={"X-CSRF-Token": token})

    def active_bookings(self, slot_id):
        with closing(connect(self.database)) as db:
            return db.execute(
                "SELECT student_id FROM bookings WHERE slot_id = ? AND status IN ('PENDING','APPROVED')",
                (slot_id,),
            ).fetchall()

    def open_slot(self, admin, token, equipment_id, start, end):
        response = self.post_json(
            admin, token, f"/api/admin/equipment/{equipment_id}/slots",
            {"starts_at": iso(start), "ends_at": iso(end)},
        )
        self.assertEqual(response.status_code, 201, response.get_data(as_text=True))
        return response.get_json()["data"]["id"]

    def test_open_query_book_cancel_and_rebook(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        yi, yi_token = self.login("yi")

        equipment = self.post_json(admin, admin_token, "/api/admin/equipment", {"name": "样例相机"})
        self.assertEqual(equipment.status_code, 201)
        equipment_id = equipment.get_json()["data"]["id"]
        slot_id = self.open_slot(admin, admin_token, equipment_id, START, START + timedelta(hours=1))

        # A：两个学生视图都能查到同一台器材与同一个可约时段。
        for client in (jia, yi):
            listing = client.get("/api/equipment").get_json()["data"]["items"]
            self.assertEqual([item["name"] for item in listing], ["样例相机"])
            slots = client.get(f"/api/equipment/{equipment_id}/slots").get_json()["data"]["items"]
            self.assertEqual([item["id"] for item in slots], [slot_id])

        # B：甲提交，立即待审批并占用。
        submitted = self.post_json(jia, jia_token, "/api/bookings", {"slot_id": slot_id})
        self.assertEqual(submitted.status_code, 201)
        booking_id = submitted.get_json()["data"]["id"]

        # D：我的预约出现待审批；A 的可约列表移除该时段；C 的安排看到同一笔。
        mine = jia.get("/api/me/bookings").get_json()["data"]["items"]
        self.assertEqual([(item["id"], item["status"]) for item in mine], [(booking_id, "PENDING")])
        self.assertEqual(
            yi.get(f"/api/equipment/{equipment_id}/slots").get_json()["data"]["items"], []
        )
        schedule = admin.get("/api/admin/bookings").get_json()["data"]["items"]
        self.assertEqual([(item["id"], item["status"]) for item in schedule], [(booking_id, "PENDING")])

        # D：甲取消，释放占用，页面显示已取消。
        cancelled = self.post_json(jia, jia_token, f"/api/bookings/{booking_id}/cancel", {})
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.get_json()["data"]["status"], "CANCELLED")
        self.assertIn("已取消", jia.get("/me/bookings").get_data(as_text=True))

        # A/B：乙重约成功，产生新 ID；旧记录保持失效。
        rebooked = self.post_json(yi, yi_token, "/api/bookings", {"slot_id": slot_id})
        self.assertEqual(rebooked.status_code, 201, rebooked.get_data(as_text=True))
        new_id = rebooked.get_json()["data"]["id"]
        self.assertNotEqual(new_id, booking_id)

        # 三处视图 + 库内终态一致：只有乙的新预约有效。
        self.assertEqual([item["id"] for item in jia.get("/api/me/bookings").get_json()["data"]["items"]], [booking_id])
        self.assertEqual([item["id"] for item in yi.get("/api/me/bookings").get_json()["data"]["items"]], [new_id])
        self.assertEqual(
            [(item["id"], item["status"]) for item in admin.get("/api/admin/bookings").get_json()["data"]["items"]],
            [(booking_id, "CANCELLED"), (new_id, "PENDING")],
        )
        self.assertEqual([row[0] for row in self.active_bookings(slot_id)], [3])

    def test_adjacent_slots_and_two_equipment_share_one_time_window(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        yi, yi_token = self.login("yi")

        first = self.post_json(admin, admin_token, "/api/admin/equipment", {"name": "样例相机"})
        second = self.post_json(admin, admin_token, "/api/admin/equipment", {"name": "光谱仪"})
        camera_id = first.get_json()["data"]["id"]
        spectrometer_id = second.get_json()["data"]["id"]

        # 首尾相接：14:00–15:00 之后开 15:00–16:00 允许。
        head = self.open_slot(admin, admin_token, camera_id, START, START + timedelta(hours=1))
        tail = self.open_slot(
            admin, admin_token, camera_id, START + timedelta(hours=1), START + timedelta(hours=2)
        )
        self.assertNotEqual(head, tail)

        # 两台器材可以开同一时间窗。
        other = self.open_slot(admin, admin_token, spectrometer_id, START, START + timedelta(hours=1))

        self.assertEqual(self.post_json(jia, jia_token, "/api/bookings", {"slot_id": head}).status_code, 201)
        self.assertEqual(self.post_json(yi, yi_token, "/api/bookings", {"slot_id": other}).status_code, 201)
        self.assertEqual(len(self.active_bookings(head)), 1)
        self.assertEqual(len(self.active_bookings(other)), 1)
