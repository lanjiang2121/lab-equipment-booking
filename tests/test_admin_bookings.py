"""验证预约安排在正式管理页和 API 上的筛选与访问权限。"""

import re
import tempfile
import unittest
from contextlib import closing
from datetime import UTC, datetime
from html import escape
from pathlib import Path
from unittest.mock import patch

from app import create_app
from booking.db import connect


API = "/api/admin/bookings"
PAGE = "/admin/bookings"
START = int(datetime(2030, 1, 1, 6, tzinfo=UTC).timestamp())


class AdminBookingScheduleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "booking.sqlite3"
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-only", "DATABASE": self.database})
        result = self.app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)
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
