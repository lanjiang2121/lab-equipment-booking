"""浏览器级验收：真实 Chrome 内核走通「提交 → 我的预约 → 取消 → 他人重约」。

使用 Playwright 自带的 chromium（headless shell），不依赖本机安装 Google Chrome。
"""

import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from werkzeug.security import generate_password_hash
from werkzeug.serving import make_server

from app import create_app
from booking.db import connect


PASSWORD = "browser-password"


class MyBookingsBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        cls.browser = playwright.chromium.launch()
        cls.addClassCleanup(cls.browser.close)
        cls.password_hash = generate_password_hash(PASSWORD)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "booking.sqlite3"
        app = create_app({"TESTING": True, "SECRET_KEY": "browser-tests", "DATABASE": self.database})
        result = app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)
        with closing(connect(self.database)) as db:
            db.executemany(
                "INSERT INTO users (id, username, password_hash, role) VALUES (?, ?, ?, ?)",
                [(1, "jia", self.password_hash, "STUDENT"), (2, "yi", self.password_hash, "STUDENT"),
                 (3, "admin", self.password_hash, "ADMIN")],
            )
            db.executescript("""
                INSERT INTO equipment (id, name, description, created_at) VALUES (1, '样例相机', '', 0);
                INSERT INTO slots (id, equipment_id, starts_at, ends_at, status, created_at) VALUES
                    (21, 1, unixepoch() + 3600, unixepoch() + 7200, 'OPEN', 0),
                    (22, 1, unixepoch() + 7200, unixepoch() + 10800, 'OPEN', 0);
            """)

        server = make_server("127.0.0.1", 0, app)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)
        self.origin = f"http://127.0.0.1:{server.server_port}"

    def open_page(self, username):
        context = self.browser.new_context()
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(5000)
        page.goto(self.origin + "/login")
        page.locator('[name="username"]').fill(username)
        page.locator('[name="password"]').fill(PASSWORD)
        page.locator('form[action="/login"] button').click()
        page.wait_for_url(self.origin + "/equipment")
        return page

    def submit_booking(self, page, slot_id):
        page.goto(self.origin + "/equipment/1")
        page.locator(f'[name="slot_id"][value="{slot_id}"]').check()
        with page.expect_response("**/api/bookings") as submitted:
            page.get_by_role("button", name="提交预约").click()
        self.assertEqual(submitted.value.status, 201)
        expect(page.get_by_role("status")).to_contain_text("预约已提交")

    def rows(self):
        with closing(connect(self.database)) as db:
            return [tuple(row) for row in db.execute(
                "SELECT slot_id, student_id, status FROM bookings ORDER BY id")]

    def test_submit_then_cancel_in_my_bookings_page(self):
        jia = self.open_page("jia")
        self.submit_booking(jia, 21)

        jia.goto(self.origin + "/me/bookings")
        expect(jia.get_by_role("heading", name="我的预约")).to_be_visible()
        expect(jia.get_by_role("cell", name="待审批")).to_be_visible()
        cancel = jia.get_by_role("button", name="取消")
        expect(cancel).to_be_visible()

        with jia.expect_response("**/api/bookings/*/cancel") as cancelled:
            cancel.click()
        self.assertEqual(cancelled.value.status, 200)

        expect(jia.get_by_role("cell", name="已取消")).to_be_visible()
        expect(jia.get_by_role("button", name="取消")).to_have_count(0)
        self.assertEqual(self.rows(), [(21, 1, "CANCELLED")])

        # 取消后 A 的页面重新列出该时段。
        jia.goto(self.origin + "/equipment/1")
        expect(jia.locator('[name="slot_id"][value="21"]')).to_be_attached()

    def test_another_student_rebooks_the_released_slot_in_the_browser(self):
        jia = self.open_page("jia")
        self.submit_booking(jia, 21)
        jia.goto(self.origin + "/me/bookings")
        with jia.expect_response("**/api/bookings/*/cancel"):
            jia.get_by_role("button", name="取消").click()
        expect(jia.get_by_role("cell", name="已取消")).to_be_visible()

        yi = self.open_page("yi")
        self.submit_booking(yi, 21)
        yi.goto(self.origin + "/me/bookings")
        expect(yi.get_by_role("cell", name="待审批")).to_be_visible()

        jia.reload()
        expect(jia.get_by_role("cell", name="已取消")).to_be_visible()
        self.assertEqual(self.rows(), [(21, 1, "CANCELLED"), (21, 2, "PENDING")])

    def test_cancel_failure_keeps_the_row_and_reports_the_reason(self):
        jia = self.open_page("jia")
        self.submit_booking(jia, 21)
        jia.goto(self.origin + "/me/bookings")
        expect(jia.get_by_role("button", name="取消")).to_be_visible()

        # 页面加载后再把状态改成已通过，模拟页面过期。
        with closing(connect(self.database)) as db:
            db.execute("UPDATE bookings SET status = 'APPROVED' WHERE slot_id = 21")

        with jia.expect_response("**/api/bookings/*/cancel") as cancelled:
            jia.get_by_role("button", name="取消").click()
        self.assertEqual(cancelled.value.status, 409)
        expect(jia.get_by_role("alert")).not_to_be_empty()
        expect(jia.get_by_role("cell", name="已通过")).to_be_visible(timeout=8000)
        expect(jia.get_by_role("button", name="取消")).to_have_count(0)
        self.assertEqual(self.rows(), [(21, 1, "APPROVED")])