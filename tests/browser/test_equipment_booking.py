"""通过 Chrome 和实际 Flask 接口验证器材页预约。"""

import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from threading import Event, Thread

from flask import request
from playwright.sync_api import expect, sync_playwright
from werkzeug.security import generate_password_hash
from werkzeug.serving import make_server

from app import create_app
from booking.db import connect


class EquipmentBookingBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        cls.browser = playwright.chromium.launch(channel="chrome")
        cls.addClassCleanup(cls.browser.close)
        cls.password_hash = generate_password_hash("test-password")

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "booking.sqlite3"
        app = create_app({"TESTING": True, "SECRET_KEY": "browser-tests", "DATABASE": self.database})
        result = app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)
        with closing(connect(self.database)) as db:
            db.executemany(
                "INSERT INTO users VALUES (?, ?, ?, ?)",
                [
                    (1, "student", self.password_hash, "STUDENT"),
                    (2, "other_student", self.password_hash, "STUDENT"),
                    (3, "admin", self.password_hash, "ADMIN"),
                ],
            )
            db.executescript("""
                INSERT INTO equipment VALUES (1, '样例相机', '', 0);
                INSERT INTO slots VALUES
                    (21, 1, unixepoch() + 3600, unixepoch() + 7200, 'OPEN', 0),
                    (9007199254740993, 1, unixepoch() + 7200, unixepoch() + 10800, 'OPEN', 0);
            """)

        server = make_server("127.0.0.1", 0, app)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)
        self.origin = f"http://127.0.0.1:{server.server_port}"
        context = self.browser.new_context()
        self.addCleanup(context.close)
        self.page = context.new_page()
        self.page.set_default_timeout(5000)
        self.release_post = Event()
        self.release_post.set()
        self.paused_post_path = "/api/bookings"
        self.addCleanup(self.release_post.set)

        @app.before_request
        def pause_submit():
            if request.path == self.paused_post_path and request.method == "POST":
                if not self.release_post.wait(10):
                    raise RuntimeError("浏览器测试等待放行写请求超时")

    def open_detail(self, username="student"):
        self.page.goto(self.origin + "/login")
        self.page.locator('[name="username"]').fill(username)
        self.page.locator('[name="password"]').fill("test-password")
        self.page.locator('form[action="/login"] button').click()
        self.page.wait_for_url(self.origin + ("/admin" if username == "admin" else "/equipment"))
        self.page.goto(self.origin + "/equipment/1")
        return self.page.get_by_role("button", name="提交预约")

    def select_slot(self, slot_id):
        self.page.locator(f'[name="slot_id"][value="{slot_id}"]').check()

    def bookings(self):
        with closing(connect(self.database)) as db:
            return [tuple(row) for row in db.execute(
                "SELECT slot_id, student_id, status FROM bookings ORDER BY id"
            )]

    def test_success_uses_selected_integer_and_csrf_and_suppresses_duplicate(self):
        button = self.open_detail()
        expect(button).to_be_disabled()
        self.select_slot(9007199254740993)
        expect(button).to_be_enabled()
        token = self.page.locator('meta[name="csrf-token"]').get_attribute("content")
        observed = []
        self.page.on("request", lambda request: observed.append(request)
                     if request.url == self.origin + "/api/bookings" else None)
        self.release_post.clear()
        with self.page.expect_response("**/api/bookings") as submitted:
            with self.page.expect_request("**/api/bookings"):
                button.click()
            expect(button).to_be_disabled()
            self.page.locator("#equipment-booking").dispatch_event(
                "submit", {"bubbles": True, "cancelable": True}
            )
            self.release_post.set()
        response = submitted.value
        self.assertEqual(response.status, 201)
        expect(self.page.get_by_role("status")).to_contain_text("预约已提交，待审批")
        expect(self.page.get_by_role("link", name="我的预约")).to_have_attribute("href", "/me/bookings")
        expect(self.page.locator('[data-slot-id="9007199254740993"]')).to_have_count(0)
        self.assertEqual(len(observed), 1)
        post = observed[0]
        self.assertEqual(post.method, "POST")
        self.assertEqual(post.headers["content-type"], "application/json")
        self.assertTrue(token)
        self.assertEqual(post.headers["x-csrf-token"], token)
        self.assertEqual(post.post_data_json, {"slot_id": 9007199254740993})
        self.assertEqual(self.bookings(), [(9007199254740993, 1, "PENDING")])

    def test_conflicts_refresh_in_place_then_require_a_new_selection(self):
        scenarios = (
            (
                """INSERT INTO bookings (slot_id, student_id, status, created_at, updated_at, updated_by_user_id)
                   VALUES (21, 2, 'PENDING', 0, 0, 2)""",
                "SLOT_OCCUPIED", "时段已被占用。",
            ),
            ("UPDATE slots SET status = 'CLOSED' WHERE id = 21", "SLOT_CLOSED", "时段已关闭。"),
            ("UPDATE slots SET starts_at = unixepoch() WHERE id = 21", "SLOT_NOT_BOOKABLE", "时段已不可预约。"),
        )
        posts = []
        self.page.on("request", lambda request: posts.append(request) if request.method == "POST" and
                     request.url == self.origin + "/api/bookings" else None)
        with closing(connect(self.database)) as db:
            db.execute("INSERT INTO slots VALUES (0, 1, unixepoch() + 60, unixepoch() + 120, 'OPEN', 0)")
        for index, (sql, code, message) in enumerate(scenarios, 1):
            with self.subTest(code=code):
                button = self.open_detail()
                expect(self.page.locator('[name="slot_id"][value="0"]')).to_have_count(0)
                self.select_slot(21)
                with closing(connect(self.database)) as db:
                    db.execute(sql)

                with self.page.expect_response("**/api/bookings") as submitted, \
                     self.page.expect_response("**/api/equipment/1/slots") as refreshed:
                    button.click()

                self.assertEqual(submitted.value.status, 409)
                self.assertEqual(submitted.value.json()["error"]["code"], code)
                self.assertEqual(refreshed.value.status, 200)
                self.assertEqual(refreshed.value.request.method, "GET")
                expect(self.page.get_by_role("alert")).to_have_text(message)
                expect(self.page).to_have_url(self.origin + "/equipment/1")
                expect(self.page.locator('[data-slot-id="21"]')).to_have_count(0)
                expect(self.page.locator('[name="slot_id"][value="0"]')).to_have_count(0)
                expect(self.page.locator('[name="slot_id"][value="9007199254740993"]')).to_be_focused()
                expect(self.page.locator('input[name="slot_id"]:checked')).to_have_count(0)
                expect(button).to_be_disabled()
                self.assertEqual(len(posts), index)
                with closing(connect(self.database)) as db:
                    db.execute("DELETE FROM bookings")
                    db.execute("UPDATE slots SET status = 'OPEN', starts_at = unixepoch() + 3600 WHERE id = 21")

        self.select_slot(9007199254740993)
        with self.page.expect_response("**/api/bookings") as retried:
            button.click()
        self.assertEqual(retried.value.status, 201)
        self.assertEqual(retried.value.request.post_data_json, {"slot_id": 9007199254740993})

    def test_failed_refresh_can_be_retried_and_empty_list_gets_focus(self):
        button = self.open_detail()
        self.select_slot(21)
        with closing(connect(self.database)) as db:
            db.execute("UPDATE slots SET status = 'CLOSED'")
        url = "**/api/equipment/1/slots"
        self.page.route(url, lambda route: route.abort())
        with self.page.expect_response("**/api/bookings") as submitted:
            button.press("Enter")
        self.assertEqual(submitted.value.status, 409)
        retry = self.page.get_by_role("button", name="重新查询可约时段")
        expect(retry).to_be_focused()
        expect(self.page.get_by_role("alert")).to_contain_text("可约时段刷新失败")
        self.page.unroute(url)

        with self.page.expect_response(url) as refreshed:
            retry.press("Enter")
        self.assertEqual(refreshed.value.json(), {"data": {"items": []}})
        expect(self.page.get_by_text("暂无可约时段。")).to_be_focused()
        expect(self.page.get_by_role("alert")).to_have_text("时段已关闭。")
        expect(button).to_be_hidden()
        self.assertEqual(self.bookings(), [])

    def test_submit_timeout_reports_unknown_result_without_retrying(self):
        self.page.add_init_script(
            "const originalTimeout = AbortSignal.timeout; AbortSignal.timeout = () => originalTimeout(800);"
        )
        button = self.open_detail()
        self.select_slot(21)
        self.release_post.clear()
        with self.page.expect_request("**/api/bookings"):
            button.click()
        expect(self.page.get_by_role("alert")).to_contain_text("无法确认预约结果")
        expect(self.page.get_by_role("link", name="我的预约")).to_have_count(0)
        expect(self.page.locator('input[name="slot_id"]:checked')).to_have_count(0)
        expect(button).to_be_disabled()
        self.release_post.set()

    def test_shared_csrf_error_and_read_only_admin_view(self):
        button = self.open_detail()
        self.select_slot(21)
        self.page.locator('meta[name="csrf-token"]').evaluate("(meta) => { meta.content = 'expired'; }")
        with self.page.expect_response("**/api/bookings") as submitted:
            button.click()
        self.assertEqual(submitted.value.status, 403)
        self.assertEqual(submitted.value.json()["error"]["code"], "CSRF_INVALID")
        expect(self.page.get_by_role("alert")).to_have_text("页面令牌已失效，请刷新")
        self.assertEqual(self.bookings(), [])

        button = self.open_detail("admin")
        expect(button).to_have_count(0)
        expect(self.page.locator("[data-slot-id]")).to_have_count(2)

    def test_admin_filter_waits_for_registration_and_slot_open(self):
        self.open_detail("admin")
        dashboard = self.origin + "/admin?equipment_id=1"
        for form_id, expected_path in (
            ("equipment-form", "/api/admin/equipment"),
            ("slot-form", "/api/admin/equipment/1/slots"),
        ):
            with self.subTest(form=form_id):
                self.page.goto(dashboard)
                if form_id == "equipment-form":
                    self.page.locator("#equipment-name").fill("滤镜")
                else:
                    self.page.locator("#slot-start").fill("2099-01-01T10:00:00")
                    self.page.locator("#slot-end").fill("2099-01-01T11:00:00")
                self.paused_post_path = expected_path
                self.release_post.clear()
                url = self.origin + expected_path
                submit = self.page.locator(f"#{form_id} button[type=submit]")
                filter_button = self.page.get_by_role("button", name="查看时段")
                with self.page.expect_response(url) as response:
                    try:
                        with self.page.expect_request(url):
                            submit.click()
                        expect(filter_button).to_be_disabled(timeout=1000)
                        allowed = filter_button.evaluate(
                            "(button) => button.form.dispatchEvent(new Event('submit', {cancelable: true}))"
                        )
                        self.assertFalse(allowed)
                        expect(self.page).to_have_url(dashboard)
                    finally:
                        self.release_post.set()
                self.assertEqual(response.value.status, 201)
                expect(filter_button).to_be_enabled()
