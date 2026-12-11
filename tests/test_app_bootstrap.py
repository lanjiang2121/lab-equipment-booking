"""使用正式初始化入口验证 C 的应用、数据与 B 的接入。"""

import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from werkzeug.security import check_password_hash

from app import create_app
from booking.db import connect


class AppBootstrapTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "instance" / "booking.sqlite3"
        self.app = create_app(
            {"TESTING": True, "SECRET_KEY": "test-session-key", "DATABASE": self.database}
        )

    def initialize_demo(self):
        result = self.app.test_cli_runner().invoke(args=["init-db", "--demo"])
        self.assertEqual(result.exit_code, 0, result.output)
        return result.output

    def create_slot(self, db):
        equipment_id = db.execute("SELECT id FROM equipment").fetchone()[0]
        now = db.execute("SELECT unixepoch()").fetchone()[0]
        return db.execute(
            """
            INSERT INTO slots (equipment_id, starts_at, ends_at, status, created_at)
            VALUES (?, ?, ?, 'OPEN', ?)
            """,
            (equipment_id, now + 3600, now + 7200, now),
        ).lastrowid

    def test_factory_starts_and_registers_b_once(self):
        self.assertEqual(self.app.config["DATABASE"], str(self.database.resolve()))
        booking_rules = [
            rule.rule for rule in self.app.url_map.iter_rules()
            if rule.endpoint.startswith("booking.")
        ]
        self.assertCountEqual(
            booking_rules, ["/api/bookings", "/api/bookings/<booking_id>/cancel"]
        )
        response = self.app.test_client().get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"data": {"status": "ok"}})

    def test_demo_initialization_preserves_existing_data(self):
        output = self.initialize_demo()
        with closing(connect(self.database)) as db:
            users = db.execute(
                "SELECT username, password_hash, role FROM users ORDER BY username"
            ).fetchall()
            self.assertEqual(
                [(user["username"], user["role"]) for user in users],
                [
                    ("demo_admin", "ADMIN"),
                    ("demo_student1", "STUDENT"),
                    ("demo_student2", "STUDENT"),
                ],
            )
            for user in users:
                prefix = user["username"] + ": "
                password = next(
                    line[len(prefix):] for line in output.splitlines() if line.startswith(prefix)
                )
                self.assertTrue(check_password_hash(user["password_hash"], password))

            equipment = db.execute("SELECT id, name FROM equipment").fetchall()
            self.assertEqual([item["name"] for item in equipment], ["样例相机"])
            db.execute("UPDATE equipment SET description = '自定义说明'")

            repeated_output = self.initialize_demo()
            self.assertNotIn("demo_admin: ", repeated_output)
            self.assertEqual(
                db.execute(
                    "SELECT username, password_hash, role FROM users ORDER BY username"
                ).fetchall(),
                users,
            )
            self.assertEqual(
                db.execute("SELECT id, name FROM equipment").fetchall(), equipment
            )
            self.assertEqual(
                db.execute("SELECT description FROM equipment").fetchone()[0], "自定义说明"
            )

    def test_official_schema_enforces_active_uniqueness_and_keeps_history(self):
        self.initialize_demo()
        with closing(connect(self.database)) as db:
            slot_id = self.create_slot(db)
            student_id = db.execute(
                "SELECT id FROM users WHERE username = 'demo_student1'"
            ).fetchone()[0]
            insert = """
                INSERT INTO bookings
                    (slot_id, student_id, status, created_at, updated_at, updated_by_user_id)
                VALUES (?, ?, ?, unixepoch(), unixepoch(), ?)
            """
            first = db.execute(insert, (slot_id, student_id, "PENDING", student_id)).lastrowid
            with self.assertRaises(sqlite3.IntegrityError) as exc:
                db.execute(insert, (slot_id, student_id, "APPROVED", student_id))
            self.assertEqual(exc.exception.sqlite_errorcode, sqlite3.SQLITE_CONSTRAINT_UNIQUE)
            db.execute("UPDATE bookings SET status = 'CANCELLED' WHERE id = ?", (first,))
            second = db.execute(insert, (slot_id, student_id, "PENDING", student_id)).lastrowid
            db.execute("UPDATE bookings SET status = 'REJECTED' WHERE id = ?", (second,))
            db.execute(insert, (slot_id, student_id, "PENDING", student_id))
            self.assertEqual(
                [row["status"] for row in db.execute(
                    "SELECT status FROM bookings WHERE slot_id = ? ORDER BY id", (slot_id,)
                )],
                ["CANCELLED", "REJECTED", "PENDING"],
            )

    def test_b_write_route_uses_initialized_application_database(self):
        self.initialize_demo()
        with closing(connect(self.database)) as db:
            slot_id = self.create_slot(db)
            student_id = db.execute(
                "SELECT id FROM users WHERE username = 'demo_student1'"
            ).fetchone()[0]
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["user_id"] = student_id
            session["csrf_token"] = "fixture-token"
        response = client.post(
            "/api/bookings", json={"slot_id": slot_id},
            headers={"X-CSRF-Token": "fixture-token"},
        )
        self.assertEqual(response.status_code, 201, response.get_json())
        with closing(connect(self.database)) as db:
            stored = db.execute("SELECT slot_id, student_id, status FROM bookings").fetchone()
        self.assertEqual(tuple(stored), (slot_id, student_id, "PENDING"))

    def test_environment_and_plain_initialization_create_an_empty_database(self):
        environment = {
            "BOOKING_DATABASE": str(self.database),
            "BOOKING_SECRET_KEY": "test-environment-key",
        }
        with patch.dict(os.environ, environment):
            app = create_app()
        self.assertEqual(app.config["DATABASE"], str(self.database.resolve()))
        self.assertEqual(app.secret_key, "test-environment-key")
        result = app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)
        with closing(connect(self.database)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM users").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM equipment").fetchone()[0], 0)

    def test_initialization_rejects_old_booking_schema_without_modifying_it(self):
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        self.assertIn(", 'REJECTED'", schema)
        old_schema = schema.replace(", 'REJECTED'", "", 1)
        self.database.parent.mkdir()
        with closing(connect(self.database)) as db:
            db.executescript(old_schema)
            db.execute(
                "INSERT INTO equipment(name, description, created_at) VALUES (?, ?, 1)",
                ("保留的旧器材", "不得覆盖"),
            )
        before = self.database.read_bytes()

        for demo in (False, True):
            with self.subTest(demo=demo):
                args = ["init-db", "--demo"] if demo else ["init-db"]
                result = self.app.test_cli_runner().invoke(args=args)
                self.assertEqual(result.exit_code, 1, result.output)
                self.assertIn("需要支持 REJECTED", result.output)
                self.assertIn("BOOKING_DATABASE", result.output)
                self.assertNotIn("数据库已初始化", result.output)
                self.assertEqual(self.database.read_bytes(), before)

    def test_initialization_rejects_incompatible_existing_active_index(self):
        self.initialize_demo()
        with closing(connect(self.database)) as db:
            db.execute("DROP INDEX ux_bookings_active_slot")
            db.execute(
                "CREATE UNIQUE INDEX ux_bookings_active_slot ON bookings(slot_id) "
                "WHERE status = 'PENDING'"
            )
            result = self.app.test_cli_runner().invoke(args=["init-db"])
            self.assertNotEqual(result.exit_code, 0)
            self.assertIn("有效预约索引与当前契约不一致", result.output)
            original = db.execute(
                "SELECT sql FROM sqlite_schema WHERE name = 'ux_bookings_active_slot'"
            ).fetchone()[0]
            self.assertIn("WHERE status = 'PENDING'", original)

    def test_initialization_rejects_uppercase_legacy_booking_table(self):
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        old_schema = schema.replace(", 'REJECTED'", "", 1).replace(
            "CREATE TABLE bookings", "CREATE TABLE BOOKINGS", 1
        )
        self.assertNotEqual(old_schema, schema)
        self.assertIn("CREATE TABLE BOOKINGS", old_schema)
        self.database.parent.mkdir()
        with closing(connect(self.database)) as db:
            db.executescript(old_schema)
        before = self.database.read_bytes()
        result = self.app.test_cli_runner().invoke(args=["init-db", "--demo"])
        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn("需要支持 REJECTED", result.output)
        self.assertEqual(self.database.read_bytes(), before)

    def test_schema_rejects_non_numeric_slot_times(self):
        self.initialize_demo()
        with closing(connect(self.database)) as db:
            equipment_id = db.execute("SELECT id FROM equipment").fetchone()[0]
            with self.assertRaises(sqlite3.IntegrityError) as exc:
                db.execute(
                    "INSERT INTO slots (equipment_id, starts_at, ends_at, status, created_at) "
                    "VALUES (?, 'abc', 'xyz', 'OPEN', unixepoch())", (equipment_id,),
                )
            self.assertEqual(exc.exception.sqlite_errorcode, sqlite3.SQLITE_CONSTRAINT_CHECK)
