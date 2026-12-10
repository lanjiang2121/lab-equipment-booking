"""验证通过真实登录表单建立的会话能调用 B 预约服务。"""

import re
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app import create_app
from app.auth import page_login_required
from app.equipment import list_equipment
from booking.db import connect, get_db


class AppAuthTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "booking.sqlite3"
        self.app = create_app(
            {"TESTING": True, "SECRET_KEY": "test-session-key", "DATABASE": self.database}
        )
        result = self.app.test_cli_runner().invoke(args=["init-db", "--demo"])
        self.assertEqual(result.exit_code, 0)
        self.credentials = {
            username: re.search(
                rf"^{username}: (\S+)$", result.output, re.MULTILINE
            ).group(1)
            for username in ("demo_admin", "demo_student1")
        }

    def form_token(self, client):
        page = client.get("/login")
        self.assertEqual(page.status_code, 200)
        self.assertTrue(page.cache_control.no_store)
        return re.search(
            r'name="csrf_token" value="([^"]+)"', page.get_data(as_text=True)
        ).group(1)

    def login(self, client, username):
        token = self.form_token(client)
        with client.session_transaction() as session:
            session["old_state"] = "before login"
        response = client.post(
            "/login",
            data={
                "username": username,
                "password": self.credentials[username],
                "csrf_token": token,
            },
        )
        return response, token

    def create_slot(self):
        with closing(connect(self.database)) as db:
            equipment_id = db.execute("SELECT id FROM equipment").fetchone()[0]
            now = db.execute("SELECT unixepoch()").fetchone()[0]
            return db.execute(
                """
                INSERT INTO slots (equipment_id, starts_at, ends_at, status, created_at)
                VALUES (?, ?, ?, 'OPEN', ?)
                """,
                (equipment_id, now + 3600, now + 7200, now),
            ).lastrowid

    def test_admin_registers_equipment_and_can_select_the_same_id(self):
        client = self.app.test_client()
        login, _ = self.login(client, "demo_admin")
        self.assertEqual(login.status_code, 303)
        page = client.get(login.location)
        token = re.search(r'<meta name="csrf-token" content="([^"]+)"', page.text).group(1)
        self.assertIn('action="/api/admin/equipment"', page.text)

        response = client.post(
            "/api/admin/equipment",
            json={"name": "  视频采集卡  "},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.cache_control.no_store)
        item = response.get_json()["data"]
        self.assertEqual(item, {
            "id": item["id"], "name": "视频采集卡", "description": "", "status": "REGISTERED",
        })
        self.assertEqual(response.location, f"/admin?equipment_id={item['id']}")
        page = client.get(response.location)
        self.assertIn(
            f'<option value="{item["id"]}" selected>视频采集卡（#{item["id"]}）</option>', page.text,
        )
        with closing(connect(self.database)) as db:
            self.assertEqual(list_equipment(db)[-1], item)
            self.assertIs(type(db.execute(
                "SELECT created_at FROM equipment WHERE id = ?", (item["id"],)
            ).fetchone()[0]), int)

    def test_admin_registration_rejects_invalid_fields_without_writing(self):
        client = self.app.test_client()
        self.login(client, "demo_admin")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        with closing(connect(self.database)) as db:
            before = list_equipment(db)
            for payload in (
                {}, {"name": " \t\u3000"}, {"name": 5},
                {"name": "相机", "description": None}, {"name": "相机", "status": "REGISTERED"},
                {"name": "\ud800"}, {"name": "\u0000"},
            ):
                with self.subTest(payload=payload):
                    response = client.post(
                        "/api/admin/equipment", json=payload, headers={"X-CSRF-Token": token},
                    )
                    self.assertEqual(response.status_code, 422)
                    self.assertEqual(response.get_json()["error"]["code"], "VALIDATION_ERROR")
            self.assertEqual(list_equipment(db), before)

    def test_admin_registration_location_keeps_the_exact_id_for_duplicate_names(self):
        previous_id = 2**53
        with closing(connect(self.database)) as db:
            db.execute(
                "INSERT INTO equipment (id, name, created_at) VALUES (?, '采集卡', unixepoch())",
                (previous_id,),
            )

        client = self.app.test_client()
        self.login(client, "demo_admin")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        response = client.post(
            "/api/admin/equipment", json={"name": "采集卡"}, headers={"X-CSRF-Token": token},
        )
        new_id = previous_id + 1
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.location, f"/admin?equipment_id={new_id}")
        page = client.get(response.location)
        self.assertIn(f'<option value="{previous_id}">采集卡（#{previous_id}）</option>', page.text)
        self.assertIn(f'<option value="{new_id}" selected>采集卡（#{new_id}）</option>', page.text)

    def test_admin_registration_applies_login_role_and_csrf_checks(self):
        client = self.app.test_client()
        payload = {"name": "采集卡"}
        with closing(connect(self.database)) as db:
            before = list_equipment(db)
            for username, status, code in (
                (None, 401, "UNAUTHENTICATED"),
                ("demo_student1", 403, "FORBIDDEN"),
                ("demo_admin", 403, "CSRF_INVALID"),
            ):
                with self.subTest(username=username):
                    if username:
                        self.login(client, username)
                    response = client.post("/api/admin/equipment", json=payload)
                    self.assertEqual(response.status_code, status)
                    self.assertTrue(response.cache_control.no_store)
                    self.assertEqual(response.get_json()["error"]["code"], code)
            self.assertEqual(list_equipment(db), before)

    def test_real_credentials_rotate_session_and_route_by_database_role(self):
        for username, path in (("demo_admin", "/admin"), ("demo_student1", "/equipment")):
            with self.subTest(username=username):
                client = self.app.test_client()
                response, previous_token = self.login(client, username)
                self.assertEqual(response.status_code, 303)
                self.assertEqual(response.location, path)
                self.assertTrue(response.cache_control.no_store)
                with closing(connect(self.database)) as db:
                    user_id = db.execute(
                        "SELECT id FROM users WHERE username = ?", (username,)
                    ).fetchone()[0]
                with client.session_transaction() as session:
                    self.assertEqual(set(session), {"user_id", "csrf_token"})
                    self.assertEqual(session["user_id"], user_id)
                    self.assertIs(type(session["user_id"]), int)
                    new_token = session["csrf_token"]
                    self.assertNotEqual(new_token, previous_token)
                page = client.get(path)
                self.assertEqual(page.status_code, 200)
                self.assertTrue(page.cache_control.no_store)
                self.assertIn(
                    f'<meta name="csrf-token" content="{new_token}">',
                    page.get_data(as_text=True),
                )

    def test_incorrect_credentials_are_rejected_with_the_same_message(self):
        client = self.app.test_client()
        token = self.form_token(client)
        for username in ("demo_student1", "missing_user"):
            with self.subTest(username=username):
                response = client.post(
                    "/login",
                    data={"username": username, "password": "incorrect", "csrf_token": token},
                )
                self.assertEqual(response.status_code, 401)
                self.assertIn("用户名或密码错误", response.get_data(as_text=True))
                with client.session_transaction() as session:
                    self.assertNotIn("user_id", session)

    def test_page_access_and_login_form_csrf(self):
        client = self.app.test_client()
        self.assertEqual(client.get("/equipment").location, "/login")
        token = self.form_token(client)
        response = client.post(
            "/login",
            data={
                "username": "demo_student1",
                "password": self.credentials["demo_student1"],
                "csrf_token": "无效令牌",
            },
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn("页面令牌已失效", response.get_data(as_text=True))
        self.assertIn('href="/login"', response.get_data(as_text=True))
        with client.session_transaction() as session:
            self.assertNotIn("user_id", session)
            self.assertEqual(session["csrf_token"], token)
        response, _ = self.login(client, "demo_student1")
        self.assertEqual(response.status_code, 303)
        self.assertEqual(client.get("/admin").status_code, 403)

    def test_old_token_cannot_write_and_logout_revokes_client_session(self):
        slot_id = self.create_slot()
        client = self.app.test_client()
        response, old_token = self.login(client, "demo_student1")
        self.assertEqual(response.status_code, 303)
        with client.session_transaction() as session:
            token = session["csrf_token"]
        response = client.post(
            "/api/bookings", json={"slot_id": slot_id},
            headers={"X-CSRF-Token": old_token},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()["error"]["code"], "CSRF_INVALID")
        with closing(connect(self.database)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT status FROM slots").fetchone()[0], "OPEN")

        response = client.post(
            "/api/bookings", json={"slot_id": slot_id},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            client.post("/logout", data={"csrf_token": old_token}).status_code, 403
        )
        self.assertEqual(client.get("/equipment").status_code, 200)
        response = client.post("/logout", data={"csrf_token": token})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.location, "/login")
        with client.session_transaction() as session:
            self.assertFalse(session)
        self.assertEqual(client.get("/equipment").location, "/login")
        response = client.post(
            "/api/bookings", json={"slot_id": slot_id},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["error"]["code"], "UNAUTHENTICATED")

    def test_database_switch_does_not_reuse_session_identity(self):
        original = self.app.test_client()
        response, _ = self.login(original, "demo_student1")
        self.assertEqual(response.status_code, 303)
        cookie_name = self.app.config["SESSION_COOKIE_NAME"]
        cookie = original.get_cookie(cookie_name)

        other_app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": self.app.secret_key,
                "DATABASE": self.database.with_name("other.sqlite3"),
            }
        )
        result = other_app.test_cli_runner().invoke(args=["init-db", "--demo"])
        self.assertEqual(result.exit_code, 0)
        other_client = other_app.test_client()
        other_client.set_cookie(cookie_name, cookie.value)
        self.assertEqual(other_client.get("/equipment").location, "/login")
        response = other_client.post("/api/bookings", json={"slot_id": 1})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["error"]["code"], "UNAUTHENTICATED")

    def test_login_preserves_whitespace_in_existing_username(self):
        with closing(connect(self.database)) as db:
            db.execute(
                "UPDATE users SET username = ? WHERE username = ?",
                (" demo_student1 ", "demo_student1"),
            )
        client = self.app.test_client()
        response = client.post(
            "/login",
            data={
                "username": " demo_student1 ",
                "password": self.credentials["demo_student1"],
                "csrf_token": self.form_token(client),
            },
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.location, "/equipment")

    def test_equipment_list_matches_json_for_student_and_admin(self):
        @self.app.before_request
        def reverse_unordered_reads():
            get_db().execute("PRAGMA reverse_unordered_selects = ON")

        with closing(connect(self.database)) as db:
            db.execute("DELETE FROM equipment")
            db.executemany(
                "INSERT INTO equipment (id, name, description, created_at) VALUES (?, ?, ?, 0)",
                [(32, "光谱仪", ""), (7, "探头 <便携>", "测量 & 校准")],
            )
        expected = [
            {"id": 7, "name": "探头 <便携>", "description": "测量 & 校准", "status": "REGISTERED"},
            {"id": 32, "name": "光谱仪", "description": "", "status": "REGISTERED"},
        ]
        for username in ("demo_student1", "demo_admin"):
            with self.subTest(username=username):
                client = self.app.test_client()
                response, _ = self.login(client, username)
                self.assertEqual(response.status_code, 303)
                if username == "demo_admin":
                    landing = client.get(response.location)
                    self.assertIn('href="/equipment"', landing.get_data(as_text=True))
                page = client.get("/equipment")
                api = client.get("/api/equipment")
                self.assertEqual(page.status_code, 200)
                self.assertEqual(api.status_code, 200)
                self.assertTrue(page.cache_control.no_store)
                self.assertTrue(api.cache_control.no_store)
                self.assertEqual(api.get_json(), {"data": {"items": expected}})
                html = page.get_data(as_text=True)
                self.assertLess(html.index("探头 &lt;便携&gt;"), html.index("光谱仪"))
                self.assertIn("测量 &amp; 校准", html)
                self.assertEqual(client.get("/unrelated").status_code, 404)

    def test_empty_equipment_list_refreshes_after_insert(self):
        with closing(connect(self.database)) as db:
            db.execute("DELETE FROM equipment")
        client = self.app.test_client()
        response, _ = self.login(client, "demo_student1")
        self.assertEqual(response.status_code, 303)
        api = client.get("/api/equipment")
        self.assertEqual(api.status_code, 200)
        self.assertEqual(api.get_json(), {"data": {"items": []}})
        page = client.get("/equipment")
        self.assertEqual(page.status_code, 200)
        self.assertIn("暂无已登记器材", page.get_data(as_text=True))
        with closing(connect(self.database)) as db:
            db.execute(
                "INSERT INTO equipment (id, name, description, created_at) VALUES (?, ?, ?, 0)",
                (15, "新登记相机", ""),
            )
        api = client.get("/api/equipment")
        self.assertEqual(api.get_json(), {"data": {"items": [
            {"id": 15, "name": "新登记相机", "description": "", "status": "REGISTERED"},
        ]}})
        self.assertIn("新登记相机", client.get("/equipment").get_data(as_text=True))

    def test_equipment_list_requires_a_current_user(self):
        anonymous = self.app.test_client()
        stale = self.app.test_client()
        response, _ = self.login(stale, "demo_student1")
        self.assertEqual(response.status_code, 303)
        with closing(connect(self.database)) as db:
            db.execute("DELETE FROM users WHERE username = ?", ("demo_student1",))

        for client in (anonymous, stale):
            response = client.get("/equipment")
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.location, "/login")
            response = client.get("/api/equipment")
            self.assertEqual(response.status_code, 401)
            self.assertEqual(set(response.get_json()), {"error"})
            self.assertEqual(response.get_json()["error"]["code"], "UNAUTHENTICATED")

    def test_equipment_list_rejects_unsupported_database_role(self):
        client = self.app.test_client()
        response, _ = self.login(client, "demo_student1")
        self.assertEqual(response.status_code, 303)
        with closing(connect(self.database)) as db:
            db.execute("PRAGMA ignore_check_constraints = ON")
            db.execute("UPDATE users SET role = 'VISITOR' WHERE username = 'demo_student1'")

        self.assertEqual(client.get("/equipment").status_code, 403)
        response = client.get("/api/equipment")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(set(response.get_json()), {"error"})
        self.assertEqual(response.get_json()["error"]["code"], "FORBIDDEN")

    def test_equipment_api_returns_json_for_unsupported_method(self):
        response = self.app.test_client().post("/api/equipment")
        self.assertEqual(response.status_code, 405)
        self.assertIn("GET", response.allow)
        self.assertTrue(response.cache_control.no_store)
        self.assertEqual(set(response.get_json()), {"error"})
        self.assertEqual(response.get_json()["error"]["code"], "METHOD_NOT_ALLOWED")
