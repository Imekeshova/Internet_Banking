"""Sign-in attempt limit: 5 failures in 15 minutes per email or IP, using only temporary databases.

Run from the repository root:   python -m unittest tests.test_login_limit -v
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import io
import json
import tempfile
import unittest
from unittest.mock import patch

from tests.test_bank import AMINA, ARUZHAN, DIAS
from tests.test_scheduled import FrozenDateTime
import server

PASSWORD = "DemoPass!23"
WRONG = {"error": "Email or password is incorrect"}


class LoginLimitChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for item in (
            patch.object(server, "DB_PATH", Path(temp.name) / "login.sqlite3"),
            patch.object(server, "PBKDF2_ROUNDS", 1_000),
            patch.object(server, "TRUSTED_PROXY_HOPS", 0),
            patch.object(FrozenDateTime, "current", datetime(2026, 12, 1, 6, 0, tzinfo=timezone.utc)),
            patch.object(server, "datetime", FrozenDateTime),
        ):
            item.start()
            self.addCleanup(item.stop)
        server.init_db()

    def login(self, email=DIAS, password="wrong", ip="10.0.0.1", forwarded=None):
        raw = json.dumps({"email": email, "password": password}).encode()
        handler = server.Handler.__new__(server.Handler)
        handler.path, handler.client_address = "/api/login", (ip, 50000)
        handler.headers = {"Content-Length": str(len(raw)), **({"X-Forwarded-For": forwarded} if forwarded else {})}
        handler.rfile, handler.wfile = io.BytesIO(raw), io.BytesIO()
        status, self.headers = [], {}
        handler.send_response = lambda code, message=None: status.append(code)
        handler.send_header = lambda key, value: self.headers.update({key: value})
        handler.end_headers = lambda: None
        handler.do_POST()
        return status[0], json.loads(handler.wfile.getvalue())

    def fail(self, count, **options):
        for _ in range(count):
            self.assertEqual(self.login(**options), (401, WRONG))

    def wait(self, seconds):
        FrozenDateTime.current += timedelta(seconds=seconds)

    def blocks(self):
        with server.connect() as db:
            return [tuple(row) for row in db.execute(
                "SELECT actor_user_id,entity_id,details FROM audit_logs WHERE action='Sign-in blocked' ORDER BY id")]

    def test_sixth_attempt_is_blocked_even_with_the_right_password(self):
        self.fail(5)
        for password in ("wrong", PASSWORD):
            code, data = self.login(password=password, ip="10.0.0.2")
            self.assertEqual((code, data), (429, {"error": "Too many failed sign-in attempts. Try again in 15 min"}))
            self.assertEqual(self.headers["Retry-After"], "900")
            self.assertNotIn("Set-Cookie", self.headers)

    def test_four_failures_do_not_block(self):
        self.fail(4)
        self.assertEqual(self.login(password=PASSWORD)[0], 200)

    def test_email_block_ignores_letter_case_and_spares_other_customers(self):
        self.fail(3)
        self.fail(2, email=DIAS.upper())
        self.assertEqual(self.login()[0], 429)
        self.assertEqual(self.login(email=AMINA, password=PASSWORD, ip="10.0.0.9")[0], 200)

    def test_ip_block_covers_guesses_against_different_emails(self):
        for number in range(5):
            self.fail(1, email=f"guess{number}@example.test")
        self.assertEqual(self.login(email=ARUZHAN, password=PASSWORD)[0], 429)
        self.assertEqual(self.login(email=ARUZHAN, password=PASSWORD, ip="10.0.0.2")[0], 200)

    def test_block_ends_after_fifteen_minutes_and_is_not_extended_by_attempts(self):
        self.fail(5)
        self.wait(899)
        self.assertEqual(self.login(password=PASSWORD), (429, {"error": "Too many failed sign-in attempts. Try again in 1 min"}))
        self.assertEqual(self.headers["Retry-After"], "1")
        self.wait(1)
        self.assertEqual(self.login(password=PASSWORD)[0], 200)

    def test_old_failures_leave_the_window_one_by_one(self):
        self.fail(1)
        self.wait(600)
        self.fail(4)
        self.assertEqual(self.login()[0], 429)
        self.wait(300)
        self.fail(1)
        self.assertEqual(self.login()[0], 429)

    def test_success_resets_the_email_but_not_the_ip(self):
        self.fail(4)
        self.assertEqual(self.login(password=PASSWORD)[0], 200)
        self.fail(4)
        self.assertEqual(self.login(password=PASSWORD)[0], 200)
        self.fail(4, email=AMINA)
        self.assertEqual(self.login(password=PASSWORD)[0], 200)
        self.fail(1, email=ARUZHAN)
        self.assertEqual(self.login(password=PASSWORD)[0], 429, "Own sign-ins must not hide guesses against others")

    def test_unknown_email_is_blocked_in_the_same_way(self):
        self.fail(5, email="ghost@example.test")
        self.assertEqual(self.login(email="ghost@example.test", ip="10.0.0.2")[0], 429)
        self.assertEqual(self.blocks()[0][:2], (None, "unknown"))

    def test_block_is_audited_once_and_shown_to_the_account_owner(self):
        self.fail(5, email=ARUZHAN)
        self.login(email=ARUZHAN)
        self.assertEqual(self.blocks(), [(1, "1", "Sign-in was blocked for 15 minutes after 5 failed attempts.")])

    def test_malformed_requests_are_not_counted(self):
        for _ in range(6):
            self.assertEqual(self.login(email="not-an-email")[0], 400)
            self.assertEqual(self.login(password="")[0], 400)
        self.assertEqual(self.login(password=PASSWORD)[0], 200)

    def test_block_survives_restart_and_stores_no_personal_data(self):
        self.fail(5)
        server.init_db()
        self.assertEqual(self.login()[0], 429)
        with server.connect() as db:
            text = str([tuple(row) for row in db.execute("SELECT * FROM login_attempts")])
        self.assertNotIn(DIAS, text)
        self.assertNotIn("10.0.0.1", text)

    def test_forwarded_address_is_ignored_unless_a_proxy_is_trusted(self):
        for number in range(5):
            self.fail(1, email=f"guess{number}@example.test", forwarded=f"203.0.113.{number}")
        self.assertEqual(self.login(email=ARUZHAN, password=PASSWORD, forwarded="198.51.100.1")[0], 429)

    def test_trusted_proxy_separates_clients_and_cannot_be_spoofed(self):
        with patch.object(server, "TRUSTED_PROXY_HOPS", 1):
            for number in range(5):  # the client invents the first address; the proxy appends the real one
                self.fail(1, email=f"guess{number}@example.test", forwarded=f"203.0.113.{number}, 198.51.100.7")
            self.assertEqual(self.login(email=ARUZHAN, password=PASSWORD, forwarded="192.0.2.1, 198.51.100.7")[0], 429)
            self.assertEqual(self.login(email=ARUZHAN, password=PASSWORD, forwarded="198.51.100.8")[0], 200)

    def test_broken_forwarded_header_falls_back_to_the_connection(self):
        with patch.object(server, "TRUSTED_PROXY_HOPS", 2):
            for number, value in enumerate((None, "203.0.113.1", "junk, 203.0.113.1", "", ",")):
                self.fail(1, email=f"guess{number}@example.test", forwarded=value)
            self.assertEqual(self.login(email=ARUZHAN, password=PASSWORD)[0], 429)


if __name__ == "__main__":
    unittest.main()
