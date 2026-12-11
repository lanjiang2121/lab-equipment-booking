"""验证正式管理页和 API 的预约查询与处理。"""

import re
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime
from html import escape, unescape
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from app import create_app
from booking.db import connect, get_db
from booking.service import approve_booking, cancel_admin_booking, has_active_booking, reject_booking


API = "/api/admin/bookings"
PAGE = "/admin/bookings"
START = int(datetime(2030, 1, 1, 6, tzinfo=UTC).timestamp())
TOKEN = {"X-CSRF-Token": "test-csrf"}


class AdminBookingScheduleTests(unittest.TestCase):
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
            db.executescript("""
                INSERT INTO users VALUES
                    (1,'管理员','fixture','ADMIN'),(2,'学生甲','fixture','STUDENT'),(3,'学生乙','fixture','STUDENT');
                INSERT INTO equipment VALUES (1,'样例相机','',0),(2,'光谱仪 <R&D>','',0);
            """)
            db.executemany(
                "INSERT INTO slots VALUES (?, ?, ?, ?, 'OPEN', 0)",
                [(21, 1, START, START + 3600), (22, 2, START + 3600, START + 7200)],
            )
            db.executescript("""
                INSERT INTO bookings VALUES
                    (51,21,2,'PENDING',0,0,2), (52,22,3,'APPROVED',0,0,1),
                    (53,21,3,'CANCELLED',0,0,3), (54,22,2,'REJECTED',0,0,1);
            """)

    def client(self, actor=1):
        client = self.app.test_client()
        if actor is not None:
            with client.session_transaction() as session:
                session.update(user_id=actor, csrf_token="test-csrf")
        return client

    def page_ids(self, response):
        return [int(value) for value in re.findall(r'<th scope="row">(\d+)</th>', response.text)]

    def snapshot(self):
        with closing(connect(self.database)) as db:
            return tuple(
                [tuple(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY id")]
                for table in ("bookings", "slots")
            )

    def test_page_and_json_show_same_records_and_persisted_states(self):
        client = self.client()
        self.assertIn('href="/admin/bookings"', client.get("/admin").text)
        response = client.get(API)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cache_control.no_store)
        items = response.json["data"]["items"]
        self.assertEqual(items[0], {
            "id": 51, "student_id": 2, "slot_id": 21, "equipment_id": 1,
            "equipment_name": "样例相机", "starts_at": "2030-01-01T06:00:00Z",
            "ends_at": "2030-01-01T07:00:00Z", "status": "PENDING",
        })
        self.assertEqual([item["status"] for item in items], ["PENDING", "CANCELLED", "APPROVED", "REJECTED"])
        page = client.get(PAGE)
        self.assertTrue(page.cache_control.no_store)
        self.assertEqual(self.page_ids(page), [51, 53, 52, 54])
        self.assertIn("2030-01-01 14:00:00+08:00", page.text)
        rows = dict(re.findall(r'<tr>\s*<th scope="row">(\d+)</th>(.*?)</tr>', page.text, re.S))
        labels = {51: "待审批", 52: "已通过", 53: "已取消", 54: "已驳回"}
        for item in items:
            row = rows[str(item["id"])]
            self.assertIn(f'<td>{item["student_id"]}</td>', row)
            self.assertIn(f'<td>{escape(item["equipment_name"])}（#{item["equipment_id"]}）</td>', row)
            self.assertEqual(re.findall(r'<time datetime="([^"]+)">', row), [item["starts_at"], item["ends_at"]])
            self.assertIn(f'<td>{labels[item["id"]]}</td>', row)

    def test_filtering_by_equipment_state_and_combination_matches_page(self):
        client = self.client()
        for query, expected in (
            ({"equipment_id": "1"}, [51, 53]),
            ({"status": "APPROVED"}, [52]),
            ({"equipment_id": "2", "status": "REJECTED"}, [54]),
            ({"equipment_id": "1", "status": "APPROVED"}, []),
            ({"equipment_id": "99"}, []),
            ({"equipment_id": "", "status": ""}, [51, 53, 52, 54]),
        ):
            with self.subTest(query=query):
                response = client.get(API, query_string=query)
                self.assertEqual(response.status_code, 200)
                self.assertEqual([item["id"] for item in response.json["data"]["items"]], expected)
                page = client.get(PAGE, query_string=query)
                self.assertEqual(page.status_code, 200)
                self.assertEqual(self.page_ids(page), expected)
                if not expected:
                    self.assertIn("暂无符合条件的预约", page.text)
        page = client.get(PAGE, query_string={"equipment_id": 99})
        self.assertIn('<option value="99" selected>器材 #99（不可用）</option>', page.text)
        self.assertIn('href="/admin/bookings?equipment_id=2"', client.get("/admin?equipment_id=2").text)
        self.assertIn('href="/admin?equipment_id=2"', client.get(PAGE + "?equipment_id=2").text)

    def test_selected_equipment_pending_shortcut_reuses_read_only_schedule(self):
        with closing(connect(self.database)) as db:
            db.execute("INSERT INTO slots VALUES (23, 2, ?, ?, 'OPEN', 0)",
                       (START + 7200, START + 10800))
            db.execute("INSERT INTO bookings VALUES (55,23,3,'PENDING',0,0,3)")

        admin = self.client()
        before = self.snapshot()
        for url, equipment_id, expected, all_statuses in (
            ("/admin?equipment_id=1", 1, [51], [51, 53]),
            ("/admin?equipment_id=2", 2, [55], [52, 54, 55]),
            ("/admin", 1, [51], [51, 53, 52, 54, 55]),
        ):
            with self.subTest(url=url):
                dashboard = admin.get(url)
                match = re.search(r'<a href="([^"]+)">查看本器材待审批</a>', dashboard.text)
                self.assertIsNotNone(match, "器材管理页缺少待审批快捷入口")
                shortcut = unescape(match[1])
                self.assertEqual(shortcut, f"{PAGE}?equipment_id={equipment_id}&status=PENDING")
                page = admin.get(shortcut)
                self.assertEqual(page.status_code, 200)
                self.assertEqual(self.page_ids(page), expected)
                self.assertIn('<option value="PENDING" selected>', page.text)
                self.assertEqual(self.client(2).get(shortcut).status_code, 403)
                self.assertEqual(self.client(None).get(shortcut).location, "/login")
                ordinary = re.search(r'<a href="([^"]+)">查看预约安排</a>', dashboard.text)
                self.assertIsNotNone(ordinary)
                self.assertEqual(self.page_ids(admin.get(unescape(ordinary[1]))), all_statuses)
        self.assertEqual(self.snapshot(), before)

        self.assertEqual(admin.post(f"{API}/51/approve", json={}, headers=TOKEN).status_code, 200)
        after_approval = self.snapshot()
        page = admin.get(PAGE, query_string={"equipment_id": 1, "status": "PENDING"})
        self.assertEqual(page.status_code, 200)
        self.assertEqual(self.page_ids(page), [])
        self.assertIn("暂无符合条件的预约", page.text)
        self.assertEqual(self.page_ids(admin.get(PAGE, query_string={"equipment_id": 1})), [51, 53])
        self.assertEqual(self.snapshot(), after_approval)
        self.assertNotIn("查看本器材待审批", admin.get("/admin?equipment_id=99").text)

        with closing(connect(self.database)) as db:
            db.executescript("DELETE FROM bookings; DELETE FROM slots; DELETE FROM equipment;")
        self.assertNotIn("查看本器材待审批", admin.get("/admin").text)

    def test_invalid_filters_are_rejected_without_showing_unfiltered_records(self):
        client = self.client()
        for query in ({"equipment_id": "0"}, {"equipment_id": "invalid"}, {"status": "OPEN"}):
            with self.subTest(query=query):
                response = client.get(API, query_string=query)
                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json["error"]["code"], "VALIDATION_ERROR")
                self.assertNotIn("data", response.json)
                page = client.get(PAGE, query_string=query)
                self.assertEqual(page.status_code, 422)
                self.assertIn("筛选条件不正确", page.text)
                self.assertEqual(self.page_ids(page), [])
        repeated = "?equipment_id=2&status=&status=APPROVED"
        self.assertEqual(client.get(API + repeated).status_code, 422)
        page = client.get(PAGE + repeated)
        self.assertEqual(page.status_code, 422)
        self.assertIn("请重新选择状态", page.text)
        self.assertIn('<option value="2" selected>光谱仪', page.text)
        self.assertEqual(self.page_ids(page), [])
        self.assertEqual(client.get(API + "?equipment_id=&equipment_id=2").status_code, 422)

    def test_page_labels_utc_when_an_interval_exceeds_local_date_range(self):
        starts_at = int(datetime(9999, 12, 31, 15, 59, 59, tzinfo=UTC).timestamp())
        with closing(connect(self.database)) as db:
            db.execute("UPDATE slots SET starts_at = ?, ends_at = ? WHERE id = 22", (starts_at, starts_at + 1))
        page = self.client().get(PAGE, query_string={"equipment_id": 2, "status": "APPROVED"})
        self.assertEqual(self.page_ids(page), [52])
        self.assertIn('datetime="9999-12-31T15:59:59Z">9999-12-31T15:59:59Z', page.text)
        self.assertIn('datetime="9999-12-31T16:00:00Z">9999-12-31T16:00:00Z', page.text)
        self.assertIn("（UTC）", page.text)

    def test_access_checks_run_before_filtering_or_reading_records(self):
        with patch("app.admin.list_booking_schedule") as query:
            for actor, status, code in ((None, 401, "UNAUTHENTICATED"), (2, 403, "FORBIDDEN")):
                with self.subTest(actor=actor):
                    response = self.client(actor).get(API, query_string={"status": "invalid"})
                    self.assertEqual(response.status_code, status)
                    self.assertTrue(response.cache_control.no_store)
                    self.assertEqual(set(response.json), {"error"})
                    self.assertEqual(response.json["error"]["code"], code)
            self.assertEqual(self.client(None).get(PAGE).location, "/login")
            page = self.client(2).get(PAGE)
            self.assertEqual(page.status_code, 403)
            self.assertNotIn("样例相机", page.text)
            query.assert_not_called()

    def test_actions_delegate_once_update_page_and_enforce_slot_occupancy(self):
        admin = self.client()
        student = self.client(2)
        cases = (
            ("approve", approve_booking, 51, 21, "APPROVED", "已通过"),
            ("cancel", cancel_admin_booking, 52, 22, "CANCELLED", "已取消"),
            ("reject", reject_booking, 55, 22, "REJECTED", "已驳回"),
        )
        for action, service, booking_id, slot_id, state, label in cases:
            with self.subTest(action=action):
                if action == "reject":
                    created = student.post("/api/bookings", json={"slot_id": slot_id}, headers=TOKEN)
                    self.assertEqual(created.status_code, 201)
                    self.assertEqual(created.json["data"]["id"], booking_id)
                with patch(f"app.admin.{service.__name__}", wraps=service) as command:
                    result = admin.post(f"{API}/{booking_id}/{action}", json={}, headers=TOKEN)
                    self.assertEqual(result.status_code, 200)
                    self.assertTrue(result.cache_control.no_store)
                    command.assert_called_once()
                    self.assertEqual(command.call_args.args[1:], (1, booking_id))
                self.assertEqual(result.json, {"data": {"id": booking_id, "slot_id": slot_id, "status": state}})
                page = admin.get(PAGE, query_string={"status": state})
                row = re.search(rf'<th scope="row">{booking_id}</th>(.*?)</tr>', page.text, re.S)
                self.assertIn(f"<td>{label}</td>", row[1])
                if state != "APPROVED":
                    self.assertNotIn("formaction", row[1])
                with closing(connect(self.database)) as db:
                    self.assertEqual(has_active_booking(db, slot_id), state == "APPROVED")
        booked_again = self.client(3).post("/api/bookings", json={"slot_id": 22}, headers=TOKEN)
        self.assertEqual(booked_again.status_code, 201)
        self.assertNotIn(booked_again.json["data"]["id"], (52, 55))

    def test_action_buttons_use_booking_id_and_match_eligible_states(self):
        page = self.client().get(PAGE)
        actions = re.findall(r'formaction="/api/admin/bookings/(\d+)/(\w+)"', page.text)
        self.assertEqual(actions, [("51", "approve"), ("51", "reject"), ("51", "cancel"), ("52", "cancel")])
        self.assertIn('src="/static/admin-actions.js"', page.text)

    def test_action_rejections_leave_bookings_and_slots_unchanged(self):
        admin = self.client()
        student, approved_student, anonymous = self.client(2), self.client(3), self.client(None)
        before = self.snapshot()
        for action in ("approve", "reject", "cancel"):
            for actor, booking_id, body, headers, status, code in (
                (admin, 51, {"status": "APPROVED"}, TOKEN, 422, "VALIDATION_ERROR"),
                (admin, "invalid", {}, TOKEN, 422, "VALIDATION_ERROR"),
                (admin, 999, {}, TOKEN, 404, "NOT_FOUND"),
                (student, 51, {}, TOKEN, 403, "FORBIDDEN"),
                (approved_student, 52, {}, TOKEN, 403, "FORBIDDEN"),
                (approved_student, 52, {"extra": True}, {}, 403, "FORBIDDEN"),
                (anonymous, "invalid", {"extra": True}, {}, 401, "UNAUTHENTICATED"),
                (admin, 51, {}, {}, 403, "CSRF_INVALID"),
            ):
                with self.subTest(action=action, code=code):
                    response = actor.post(f"{API}/{booking_id}/{action}", json=body, headers=headers)
                    self.assertEqual(response.status_code, status)
                    self.assertEqual(response.json["error"]["code"], code)
                    self.assertEqual(set(response.json), {"error"})
                    self.assertEqual(self.snapshot(), before)

    def test_admin_cancelling_pending_booking_before_start_allows_another_student_to_book(self):
        cancelled = self.client().post(f"{API}/51/cancel", json={}, headers=TOKEN)
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.json["data"], {"id": 51, "slot_id": 21, "status": "CANCELLED"})
        replacement = self.client(3).post("/api/bookings", json={"slot_id": 21}, headers=TOKEN)
        self.assertEqual(replacement.status_code, 201)
        self.assertNotEqual(replacement.json["data"]["id"], 51)
        with closing(connect(self.database)) as db:
            self.assertEqual(db.execute("SELECT status FROM bookings WHERE id = 51").fetchone()[0], "CANCELLED")

    def test_admin_booking_time_boundaries_use_b_service(self):
        admin = self.client()
        self.now = START
        before = self.snapshot()
        for action, code in (("approve", "BOOKING_TIME_CONFLICT"), ("cancel", "BOOKING_IN_PROGRESS")):
            response = admin.post(f"{API}/51/{action}", json={}, headers=TOKEN)
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.json["error"]["code"], code)
            self.assertEqual(self.snapshot(), before)
        self.now = START + 3600
        response = admin.post(f"{API}/51/cancel", json={}, headers=TOKEN)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["status"], "CANCELLED")

    def test_admin_approval_racing_student_cancellation_has_one_winner(self):
        start = Barrier(2, timeout=5)

        def act(actor, path):
            client = self.client(actor)
            start.wait()
            return client.post(path, json={}, headers=TOKEN)

        with ThreadPoolExecutor(max_workers=2) as workers:
            approval = workers.submit(act, 1, f"{API}/51/approve")
            cancellation = workers.submit(act, 2, "/api/bookings/51/cancel")
            responses = [approval.result(timeout=10), cancellation.result(timeout=10)]
        self.assertCountEqual([result.status_code for result in responses], [200, 409])
        success = next(result for result in responses if result.status_code == 200)
        failure = next(result for result in responses if result.status_code == 409)
        self.assertEqual(failure.json["error"]["code"], "BOOKING_STATE_CONFLICT")
        status = success.json["data"]["status"]
        self.assertIn(status, ("APPROVED", "CANCELLED"))
        with closing(connect(self.database)) as db:
            self.assertEqual(db.execute("SELECT status FROM bookings WHERE id = 51").fetchone()[0], status)
            self.assertEqual(has_active_booking(db, 21), status == "APPROVED")
