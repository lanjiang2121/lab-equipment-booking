"""故事 3.4 整站业务状态与重约验收：九条断言全部走正式入口。"""

import tempfile
import unittest
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import create_app
from booking.db import connect, get_db


START = datetime(2030, 1, 1, 6, tzinfo=UTC)
PASSWORD = "acceptance-password"


def iso(moment):
    return moment.isoformat(timespec="seconds").replace("+00:00", "Z")


class BusinessStateAcceptanceTests(unittest.TestCase):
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
                    (4, "bing", password_hash, "STUDENT"),
                ],
            )
            db.execute("INSERT INTO equipment (id, name, description, created_at) VALUES (1, '样例相机', '', 0)")

    # ---------- 基础设施 ----------

    def login(self, username):
        client = self.app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        response = client.post(
            "/login", data={"username": username, "password": PASSWORD, "csrf_token": token}
        )
        self.assertEqual(response.status_code, 303, response.get_data(as_text=True))
        with client.session_transaction() as session:
            return client, session["csrf_token"]

    def post(self, client, token, url, payload=None):
        return client.post(url, json=payload or {}, headers={"X-CSRF-Token": token})

    def open_slot(self, admin, token, offset_hours, duration=1):
        start = START + timedelta(hours=offset_hours)
        response = self.post(
            admin, token, "/api/admin/equipment/1/slots",
            {"starts_at": iso(start), "ends_at": iso(start + timedelta(hours=duration))},
        )
        self.assertEqual(response.status_code, 201, response.get_data(as_text=True))
        return response.get_json()["data"]["id"]

    def book(self, client, token, slot_id):
        return self.post(client, token, "/api/bookings", {"slot_id": slot_id})

    def bookable_ids(self, client, equipment_id=1):
        response = client.get(f"/api/equipment/{equipment_id}/slots")
        self.assertEqual(response.status_code, 200)
        return [item["id"] for item in response.get_json()["data"]["items"]]

    def my_items(self, client):
        return client.get("/api/me/bookings").get_json()["data"]["items"]

    def schedule(self, admin):
        return admin.get("/api/admin/bookings").get_json()["data"]["items"]

    def slots_of(self, admin):
        return {item["id"]: item for item in admin.get("/api/admin/slots").get_json()["data"]["items"]}

    def db_status(self, booking_id):
        with closing(connect(self.database)) as db:
            return db.execute("SELECT status FROM bookings WHERE id = ?", (booking_id,)).fetchone()[0]

    def active_count(self, slot_id):
        with closing(connect(self.database)) as db:
            return db.execute(
                "SELECT COUNT(*) FROM bookings WHERE slot_id = ? AND status IN ('PENDING','APPROVED')",
                (slot_id,),
            ).fetchone()[0]

    # ---------- 断言 1：通过后继续占用 ----------

    def test_01_approval_keeps_occupancy_and_is_visible_everywhere(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        yi, yi_token = self.login("yi")
        jia_slot, yi_slot = self.open_slot(admin, admin_token, 1), self.open_slot(admin, admin_token, 2)

        jia_booking = self.book(jia, jia_token, jia_slot).get_json()["data"]["id"]
        yi_booking = self.book(yi, yi_token, yi_slot).get_json()["data"]["id"]

        approved = self.post(admin, admin_token, f"/api/admin/bookings/{jia_booking}/approve")
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.get_json()["data"]["status"], "APPROVED")

        self.assertEqual(self.db_status(jia_booking), "APPROVED")
        self.assertEqual(self.active_count(jia_slot), 1)
        self.assertEqual(
            [(item["id"], item["status"]) for item in self.schedule(admin) if item["id"] == jia_booking],
            [(jia_booking, "APPROVED")],
        )
        self.assertEqual(
            [(item["id"], item["status"]) for item in self.my_items(jia) if item["id"] == jia_booking],
            [(jia_booking, "APPROVED")],
        )
        self.assertEqual([item["id"] for item in self.my_items(yi)], [yi_booking])
        self.assertNotIn(jia_slot, self.bookable_ids(yi))
        self.assertEqual(self.book(yi, yi_token, jia_slot).status_code, 409)

    # ---------- 断言 2：驳回释放并可重约 ----------

    def test_02_rejection_releases_slot_and_allows_a_new_booking(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        yi, yi_token = self.login("yi")
        slot_id = self.open_slot(admin, admin_token, 1)

        old_id = self.book(jia, jia_token, slot_id).get_json()["data"]["id"]
        rejected = self.post(admin, admin_token, f"/api/admin/bookings/{old_id}/reject")
        self.assertEqual(rejected.status_code, 200)
        self.assertEqual(rejected.get_json()["data"]["status"], "REJECTED")

        self.assertEqual(self.db_status(old_id), "REJECTED")
        self.assertEqual(self.my_items(jia)[0]["status"], "REJECTED")
        self.assertIn(slot_id, self.bookable_ids(yi))

        again = self.book(yi, yi_token, slot_id)
        self.assertEqual(again.status_code, 201)
        new_id = again.get_json()["data"]["id"]
        self.assertNotEqual(new_id, old_id)
        self.assertEqual(again.get_json()["data"]["status"], "PENDING")
        self.assertEqual(self.active_count(slot_id), 1)

    # ---------- 断言 3：三种取消后都能重约 ----------

    def test_03_all_three_cancel_paths_release_the_slot_for_rebooking(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        yi, yi_token = self.login("yi")

        # 本人取消待审批
        first = self.open_slot(admin, admin_token, 1)
        old = self.book(jia, jia_token, first).get_json()["data"]["id"]
        self.assertEqual(self.post(jia, jia_token, f"/api/bookings/{old}/cancel").status_code, 200)
        self.assertIn(first, self.bookable_ids(yi))
        self.assertEqual(self.book(yi, yi_token, first).status_code, 201)

        # 管理员取消待审批
        second = self.open_slot(admin, admin_token, 2)
        old = self.book(jia, jia_token, second).get_json()["data"]["id"]
        self.assertEqual(self.post(admin, admin_token, f"/api/admin/bookings/{old}/cancel").status_code, 200)
        self.assertIn(second, self.bookable_ids(yi))
        self.assertEqual(self.book(yi, yi_token, second).status_code, 201)

        # 管理员取消已通过
        third = self.open_slot(admin, admin_token, 3)
        old = self.book(jia, jia_token, third).get_json()["data"]["id"]
        self.assertEqual(self.post(admin, admin_token, f"/api/admin/bookings/{old}/approve").status_code, 200)
        self.assertEqual(self.post(admin, admin_token, f"/api/admin/bookings/{old}/cancel").status_code, 200)
        self.assertIn(third, self.bookable_ids(yi))
        self.assertEqual(self.book(yi, yi_token, third).status_code, 201)

        # 三次重约都产生新的有效预约，旧记录一律失效。
        active = [item for item in self.my_items(yi) if item["status"] == "PENDING"]
        self.assertEqual(len(active), 3)
        for slot_id in (first, second, third):
            self.assertEqual(self.active_count(slot_id), 1)

    # ---------- 断言 4：进行中拒绝管理员取消 ----------

    def test_04_admin_cancel_is_refused_during_the_slot(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        slot_id = self.open_slot(admin, admin_token, 0)
        booking_id = self.book(jia, jia_token, slot_id).get_json()["data"]["id"]

        for moment in (START, START + timedelta(minutes=30)):
            self.now = int(moment.timestamp())
            response = self.post(admin, admin_token, f"/api/admin/bookings/{booking_id}/cancel")
            self.assertEqual(response.status_code, 409, moment.isoformat())
            self.assertEqual(response.get_json()["error"]["code"], "BOOKING_IN_PROGRESS")
            self.assertEqual(self.db_status(booking_id), "PENDING")
            self.assertEqual(self.active_count(slot_id), 1)
            self.assertEqual(self.slots_of(admin)[slot_id]["has_active_booking"], True)
            self.assertNotIn(slot_id, self.bookable_ids(jia))

    # ---------- 断言 5：结束后取消并双标记 ----------

    def test_05_cancel_at_ends_at_shows_cancelled_and_ended(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        yi, yi_token = self.login("yi")
        slot_id = self.open_slot(admin, admin_token, 0)
        booking_id = self.book(jia, jia_token, slot_id).get_json()["data"]["id"]
        self.assertEqual(self.post(admin, admin_token, f"/api/admin/bookings/{booking_id}/approve").status_code, 200)

        self.now = int((START + timedelta(hours=1)).timestamp())
        before = self.my_items(jia)[0]
        self.assertTrue(before["is_ended"])
        self.assertEqual(before["status"], "APPROVED")

        cancelled = self.post(admin, admin_token, f"/api/admin/bookings/{booking_id}/cancel")
        self.assertEqual(cancelled.status_code, 200)
        page = jia.get("/me/bookings").get_data(as_text=True)
        self.assertIn("已取消", page)
        self.assertIn("已结束", page)
        self.assertEqual(self.slots_of(admin)[slot_id]["has_active_booking"], False)
        self.assertNotIn(slot_id, self.bookable_ids(yi))
        self.assertEqual(self.book(yi, yi_token, slot_id).status_code, 409)

    # ---------- 断言 6：旧取消重放不影响新预约 ----------

    def test_06_replaying_an_old_cancel_cannot_touch_the_new_booking(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        yi, yi_token = self.login("yi")
        bing, bing_token = self.login("bing")
        slot_id = self.open_slot(admin, admin_token, 1)

        old_id = self.book(jia, jia_token, slot_id).get_json()["data"]["id"]
        self.assertEqual(self.post(jia, jia_token, f"/api/bookings/{old_id}/cancel").status_code, 200)
        new_id = self.book(yi, yi_token, slot_id).get_json()["data"]["id"]

        replay = self.post(jia, jia_token, f"/api/bookings/{old_id}/cancel")
        self.assertEqual(replay.status_code, 409)
        self.assertEqual(replay.get_json()["error"]["code"], "BOOKING_STATE_CONFLICT")
        self.assertEqual(self.book(bing, bing_token, slot_id).status_code, 409)

        self.assertEqual(self.db_status(old_id), "CANCELLED")
        self.assertEqual(self.db_status(new_id), "PENDING")
        self.assertEqual(self.active_count(slot_id), 1)

    # ---------- 断言 7：关闭空时段 ----------

    def test_07_closing_slots_without_active_bookings(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        yi, yi_token = self.login("yi")
        never_used = self.open_slot(admin, admin_token, 1)
        only_cancelled = self.open_slot(admin, admin_token, 2)

        booking_id = self.book(jia, jia_token, only_cancelled).get_json()["data"]["id"]
        self.assertEqual(self.post(jia, jia_token, f"/api/bookings/{booking_id}/cancel").status_code, 200)

        for slot_id in (never_used, only_cancelled):
            response = self.post(admin, admin_token, f"/api/admin/slots/{slot_id}/close")
            self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
            self.assertEqual(response.get_json()["data"]["status"], "CLOSED")

        slots = self.slots_of(admin)
        for slot_id in (never_used, only_cancelled):
            self.assertEqual(slots[slot_id]["status"], "CLOSED")
            self.assertNotIn(slot_id, self.bookable_ids(yi))
            self.assertEqual(self.book(yi, yi_token, slot_id).status_code, 409)

    # ---------- 断言 8：有有效预约时不能关闭 ----------

    def test_08_closing_is_refused_while_bookings_are_active(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        yi, yi_token = self.login("yi")
        pending_slot = self.open_slot(admin, admin_token, 1)
        approved_slot = self.open_slot(admin, admin_token, 2)

        pending_id = self.book(jia, jia_token, pending_slot).get_json()["data"]["id"]
        approved_id = self.book(yi, yi_token, approved_slot).get_json()["data"]["id"]
        self.assertEqual(self.post(admin, admin_token, f"/api/admin/bookings/{approved_id}/approve").status_code, 200)

        for slot_id in (pending_slot, approved_slot):
            response = self.post(admin, admin_token, f"/api/admin/slots/{slot_id}/close")
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.get_json()["error"]["code"], "SLOT_HAS_ACTIVE_BOOKING")

        slots = self.slots_of(admin)
        self.assertEqual(slots[pending_slot]["status"], "OPEN")
        self.assertEqual(slots[approved_slot]["status"], "OPEN")
        self.assertEqual(self.db_status(pending_id), "PENDING")
        self.assertEqual(self.db_status(approved_id), "APPROVED")
        self.assertEqual(self.active_count(pending_slot), 1)
        self.assertEqual(self.active_count(approved_slot), 1)

    # ---------- 断言 9：取消与驳回分别保留 ----------

    def test_09_cancelled_and_rejected_history_stay_separate(self):
        admin, admin_token = self.login("admin")
        jia, jia_token = self.login("jia")
        first_slot = self.open_slot(admin, admin_token, 1)
        second_slot = self.open_slot(admin, admin_token, 2)

        cancelled_id = self.book(jia, jia_token, first_slot).get_json()["data"]["id"]
        rejected_id = self.book(jia, jia_token, second_slot).get_json()["data"]["id"]

        self.assertEqual(self.post(jia, jia_token, f"/api/bookings/{cancelled_id}/cancel").status_code, 200)
        self.assertEqual(self.post(admin, admin_token, f"/api/admin/bookings/{rejected_id}/reject").status_code, 200)

        items = {item["id"]: item["status"] for item in self.my_items(jia)}
        self.assertEqual(items, {cancelled_id: "CANCELLED", rejected_id: "REJECTED"})
        page = jia.get("/me/bookings").get_data(as_text=True)
        self.assertIn("已取消", page)
        self.assertIn("已驳回", page)