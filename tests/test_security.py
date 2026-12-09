"""Access control, session cookie and configuration checks, using only temporary databases.

Run from the repository root:   python -m unittest tests.test_security -v
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import contextlib
import inspect
import io
import json
import re
import tempfile
import unittest
from unittest.mock import patch

from tests.test_bank import AMINA, ARUZHAN, DIAS, invoke
import server

ROOT = Path(__file__).resolve().parents[1]
PASSWORD = "DemoPass!23"
NEW_PASSWORD = "CorrectHorse12"
PUBLIC = {"/api/session", "/api/login", "/api/register", "/api/password/request-reset", "/api/password/reset",
          "/api/password/change"}
PRIVATE_GET = ("/api/profile", "/api/analytics", "/api/accounts", "/api/recipient-lookup", "/api/deposits", "/api/recipients",
               "/api/limits", "/api/audit-logs", "/api/transfers", "/api/transfers/([^/]+)")
PRIVATE_POST = ("/api/logout", "/api/profile", "/api/account/delete", "/api/next-id", "/api/deposits",
                "/api/deposits/([^/]+)/close", "/api/scheduled/([^/]+)/cancel", "/api/scheduled", "/api/risk-check",
                "/api/transfers")
ADMIN_GET = ("/api/admin/", "/api/admin/summary", "/api/admin/users", "/api/admin/transfers", "/api/admin/search")
ADMIN_POST = ("/api/admin/users", "/api/admin/users/([0-9]{1,9})(?:/(block|unblock|delete))?")


class SecurityChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for item in (
            patch.object(server, "DB_PATH", Path(temp.name) / "security.sqlite3"),
            patch.object(server, "PBKDF2_ROUNDS", 1_000),
            patch.object(server, "schedule_transfer"),
            patch.object(server, "schedule_scheduled_transfer"),
            patch.dict(server.os.environ, {"BANK_PUBLIC_URL": ""}),
        ):
            item.start()
            self.addCleanup(item.stop)
        server.init_db()

    def login(self, email):
        code, self.headers, data = invoke("POST", "/api/login", {"email": email, "password": PASSWORD})
        self.assertEqual(code, 200)
        return self.headers["Set-Cookie"].split(";", 1)[0], data["csrfToken"]

    def rows(self, sql, *values):
        with server.connect() as db:
            return [tuple(row) for row in db.execute(sql, values)]

    @staticmethod
    def example(path):
        return path.replace("([^/]+)", "TR-" + "A" * 32).replace("([0-9]{1,9})(?:/(block|unblock|delete))?", "2/block")

    # ---------- access ----------
    def test_every_endpoint_in_the_server_is_covered_here(self):
        source = "".join(inspect.getsource(method) for method in
                         (server.Handler.do_GET, server.Handler.do_POST, server.Handler.admin_get, server.Handler.admin_post))
        found = set(re.findall(r'"(/api/[^"]*)"', source))
        self.assertEqual(found, PUBLIC | set(PRIVATE_GET) | set(PRIVATE_POST) | set(ADMIN_GET) | set(ADMIN_POST),
                         "Add a new endpoint to one of the lists so that its access is checked")

    def test_private_endpoints_require_a_session(self):
        for method, paths in (("GET", PRIVATE_GET + ADMIN_GET), ("POST", PRIVATE_POST + ADMIN_POST)):
            for path in paths:
                for cookie in ("", "bank_session=invented"):
                    with self.subTest(method=method, path=path, cookie=cookie):
                        code, _, data = invoke(method, self.example(path), {} if method == "POST" else None, cookie=cookie)
                        self.assertEqual((code, data), (401, {"error": "Please sign in to continue"}))

    def test_changes_require_the_csrf_token_of_the_same_session(self):
        cookie, _ = self.login(DIAS)
        _, other = self.login(AMINA)
        for path in PRIVATE_POST + ADMIN_POST:
            for csrf in ("", "invented", other):
                with self.subTest(path=path, csrf=csrf):
                    self.assertEqual(invoke("POST", self.example(path), {}, cookie=cookie, csrf=csrf)[0], 403)
        self.assertEqual(invoke("GET", "/api/profile", cookie=cookie)[0], 200, "Rejected requests must not end the session")

    def test_admin_endpoints_and_audit_log_reject_customers(self):
        cookie, _ = self.login(DIAS)
        for path in ADMIN_GET + ("/api/audit-logs",):
            self.assertEqual(invoke("GET", path, cookie=cookie)[0], 403, path)
        _, csrf = self.login(DIAS)
        cookie = self.headers["Set-Cookie"].split(";", 1)[0]
        for path in ADMIN_POST:
            self.assertEqual(invoke("POST", self.example(path), {}, cookie=cookie, csrf=csrf)[0], 403, path)

    def test_admin_user_management_and_search_need_admin_role_and_csrf_token(self):
        admin, admin_csrf = self.login(ARUZHAN)
        customer, customer_csrf = self.login(DIAS)
        _, foreign_csrf = self.login(AMINA)
        state = "SELECT id,full_name,email,phone_number,role,blocked_at FROM users ORDER BY id"
        before, audit = self.rows(state), self.rows("SELECT COUNT(*) FROM audit_logs")
        new_user = {"name": "Mallory", "email": "mallory@example.test", "password": NEW_PASSWORD, "role": "admin"}
        changes = (("/api/admin/users", new_user), ("/api/admin/users/3", {"name": "Amina", "role": "admin"}),
                   ("/api/admin/users/3/block", {}), ("/api/admin/users/3/unblock", {}), ("/api/admin/users/3/delete", {}))
        for path, body in changes:
            for csrf in ("", "invented", foreign_csrf, customer_csrf):
                with self.subTest(path=path, csrf=csrf):
                    self.assertEqual(invoke("POST", path, body, cookie=admin, csrf=csrf)[0], 403)
            with self.subTest(path=path, who="customer"):
                code, _, data = invoke("POST", path, body, cookie=customer, csrf=customer_csrf)
                self.assertEqual((code, data), (403, {"error": "Administrator access is required"}))
        self.assertEqual(self.rows(state), before, "Rejected requests must not change users")
        self.assertEqual(self.rows("SELECT COUNT(*) FROM audit_logs"), audit)

        code, _, data = invoke("GET", "/api/admin/search?q=amina", cookie=customer)
        self.assertEqual((code, data), (403, {"error": "Administrator access is required"}))
        code, _, data = invoke("GET", "/api/admin/search?q=amina", cookie=admin)
        self.assertEqual(code, 200)
        self.assertIn(AMINA, json.dumps(data))
        # The same requests succeed with the admin's own token, so the 403s above came from the checks.
        self.assertEqual(invoke("POST", "/api/admin/users", new_user, cookie=admin, csrf=admin_csrf)[0], 201)
        self.assertEqual(invoke("POST", "/api/admin/users/3/block", {}, cookie=admin, csrf=admin_csrf)[0], 200)
        # A demoted admin loses access on the next request, without signing out.
        with server.connect() as db:
            db.execute("UPDATE users SET role='customer' WHERE email=?", (ARUZHAN,))
        self.assertEqual(invoke("GET", "/api/admin/search?q=amina", cookie=admin)[0], 403)
        self.assertEqual(invoke("POST", "/api/admin/users/3/unblock", {}, cookie=admin, csrf=admin_csrf)[0], 403)

    def test_expired_session_is_rejected(self):
        cookie, _ = self.login(DIAS)
        with server.connect() as db:
            db.execute("UPDATE sessions SET expires_at=1")
        self.assertEqual(invoke("GET", "/api/accounts", cookie=cookie)[0], 401)

    def test_customer_responses_never_contain_other_peoples_private_data(self):
        cookie, _ = self.login(DIAS)
        strangers = self.rows("SELECT email,phone_number FROM users WHERE email<>?", DIAS)
        cards = [card for (card,) in self.rows(
            "SELECT card_number FROM accounts WHERE owner_user_id<>(SELECT id FROM users WHERE email=?)", DIAS)]
        private = [value for row in strangers for value in row] + cards + [server.format_card(card) for card in cards]
        paths = [path for path in PRIVATE_GET if path not in ("/api/audit-logs", "/api/recipient-lookup", "/api/transfers/([^/]+)")]
        paths += ["/api/recipient-lookup?card=4400430010421042", "/api/recipient-lookup?phone=%2B77011001042"]
        for path in paths:
            code, _, data = invoke("GET", path, cookie=cookie)
            self.assertEqual(code, 200, path)
            text = json.dumps(data, ensure_ascii=False)
            for value in private + ["pbkdf2", "password_hash"]:
                self.assertNotIn(value, text, path)

    def test_customer_cannot_use_another_customers_account_transfers_or_deposits(self):
        amina, amina_csrf = self.login(AMINA)
        deposit, schedule = "DP-" + "A" * 32, "TR-" + "B" * 32
        due = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
        self.assertEqual(invoke("POST", "/api/deposits", {"requestId": deposit, "fromAccountId": 3, "amount": "2000",
                                                          "termMonths": 3}, cookie=amina, csrf=amina_csrf)[0], 201)
        self.assertEqual(invoke("POST", "/api/scheduled", {"requestId": schedule, "fromAccountId": 3, "toAccountId": 1,
                                                           "amount": "1000", "scheduledFor": due}, cookie=amina, csrf=amina_csrf)[0], 201)
        foreign = self.rows("SELECT request_id FROM transfers WHERE 2 NOT IN (sender_account_id,recipient_account_id) LIMIT 1")[0][0]
        cookie, csrf = self.login(DIAS)
        before = self.rows("SELECT id,balance_cents FROM accounts ORDER BY id")
        for reference in (foreign, schedule):
            self.assertEqual(invoke("GET", f"/api/transfers/{reference}", cookie=cookie)[0], 404)
        self.assertEqual(invoke("GET", "/api/deposits", cookie=cookie)[2]["deposits"], [])
        self.assertEqual(invoke("POST", f"/api/deposits/{deposit}/close", {}, cookie=cookie, csrf=csrf)[0], 404)
        self.assertEqual(invoke("POST", f"/api/scheduled/{schedule}/cancel", {}, cookie=cookie, csrf=csrf)[0], 404)
        stolen = {"fromAccountId": 3, "toAccountId": 2, "amount": "1000", "termMonths": 3, "scheduledFor": due}
        for path, reference in (("/api/transfers", "TR-" + "C" * 32), ("/api/scheduled", "TR-" + "D" * 32),
                                ("/api/deposits", "DP-" + "E" * 32)):
            self.assertEqual(invoke("POST", path, {**stolen, "requestId": reference}, cookie=cookie, csrf=csrf)[0], 400, path)
        # Reusing another customer's references must not reveal or repeat their operations.
        self.assertEqual(invoke("POST", "/api/transfers", {"requestId": foreign, "fromAccountId": 2, "toAccountId": 1,
                                                           "amount": "1000"}, cookie=cookie, csrf=csrf)[0] in (400, 409), True)
        self.assertEqual(invoke("POST", "/api/deposits", {"requestId": deposit, "fromAccountId": 3, "amount": "2000",
                                                          "termMonths": 3}, cookie=cookie, csrf=csrf)[0], 409)
        self.assertEqual(self.rows("SELECT id,balance_cents FROM accounts ORDER BY id"), before)

    def test_profile_request_cannot_change_role_or_another_user(self):
        cookie, csrf = self.login(DIAS)
        body = {"name": "Dias T.", "email": DIAS, "phone": "+77012008821", "currentPassword": PASSWORD,
                "role": "admin", "id": 1, "user_id": 1}
        code, _, data = invoke("POST", "/api/profile", body, cookie=cookie, csrf=csrf)
        self.assertEqual((code, data["user"]["role"]), (200, "customer"))
        self.assertEqual(self.rows("SELECT email FROM users WHERE role='admin'"), [(ARUZHAN,)])
        code, _, data = invoke("POST", "/api/register", {"name": "Mallory", "email": "mallory@example.test", "role": "admin",
                                                         "password": NEW_PASSWORD, "passwordConfirmation": NEW_PASSWORD})
        self.assertEqual((code, data["user"]["role"]), (200, "customer"))

    # ---------- passwords and reset links ----------
    def change(self, old, email=DIAS):
        return invoke("POST", "/api/password/change", {"email": email, "oldPassword": old, "newPassword": NEW_PASSWORD,
                                                       "passwordConfirmation": NEW_PASSWORD})

    def test_password_change_shares_the_sign_in_limit(self):
        for number in range(3):
            self.assertEqual(self.change(f"wrong{number}")[0], 401)
        for number in range(2):
            self.assertEqual(invoke("POST", "/api/login", {"email": DIAS, "password": f"wrong{number}"})[0], 401)
        code, headers, data = self.change(PASSWORD)
        self.assertEqual(code, 429)
        self.assertIn("Too many failed sign-in attempts", data["error"])
        self.assertIn("Retry-After", headers)
        self.assertEqual(invoke("POST", "/api/login", {"email": DIAS, "password": PASSWORD})[0], 429)
        self.assertEqual(self.rows("SELECT COUNT(*) FROM audit_logs WHERE action='Sign-in blocked'"), [(1,)])

    def test_password_change_still_works_after_a_few_mistakes(self):
        for number in range(4):
            self.assertEqual(self.change(f"wrong{number}")[0], 401)
        self.assertEqual(self.change(PASSWORD)[0], 200)
        self.assertEqual(self.rows("SELECT COUNT(*) FROM login_attempts"), [(0,)])
        self.assertEqual(invoke("POST", "/api/login", {"email": DIAS, "password": NEW_PASSWORD})[0], 200)

    def add_reset_link(self):
        token = "T" * 43
        with server.connect() as db:
            db.execute("INSERT INTO password_reset_tokens(user_id,token_hash,created_at,expires_at) VALUES(2,?,1,99999999999)",
                       (server.hashlib.sha256(token.encode()).hexdigest(),))
        return {"token": token, "newPassword": "AnotherHorse12", "passwordConfirmation": "AnotherHorse12"}

    def test_reset_link_works_when_nothing_changed(self):
        self.assertEqual(invoke("POST", "/api/password/reset", self.add_reset_link())[0], 200)

    def test_old_reset_link_stops_working_after_password_or_email_change(self):
        link = self.add_reset_link()
        self.assertEqual(self.change(PASSWORD)[0], 200)
        self.assertEqual(invoke("POST", "/api/password/reset", link)[0], 400)
        code, headers, data = invoke("POST", "/api/login", {"email": DIAS, "password": NEW_PASSWORD})
        link, cookie = self.add_reset_link(), headers["Set-Cookie"].split(";", 1)[0]
        profile = {"name": "Dias T.", "email": "dias.new@example.test", "phone": "+77012008821", "currentPassword": NEW_PASSWORD}
        self.assertEqual(invoke("POST", "/api/profile", profile, cookie=cookie, csrf=data["csrfToken"])[0], 200)
        self.assertEqual(invoke("POST", "/api/password/reset", link)[0], 400)

    # ---------- cookie, log and configuration ----------
    def test_session_cookie_is_secure_only_for_an_https_address(self):
        for url, secure in (("", False), ("http://bank.example", False), ("ftp://https://x", False),
                            ("https://bank.example", True), ("  HTTPS://bank.example/ ", True)):
            with self.subTest(url=url), patch.dict(server.os.environ, {"BANK_PUBLIC_URL": url}):
                cookie, csrf = self.login(DIAS)
                cookies = [self.headers["Set-Cookie"]]
                cookies.append(invoke("POST", "/api/logout", {}, cookie=cookie, csrf=csrf)[1]["Set-Cookie"])
                for value in cookies:
                    self.assertEqual("Secure" in value.split("; "), secure, value)
                    self.assertTrue({"HttpOnly", "SameSite=Strict", "Path=/"} <= set(value.split("; ")))
                self.assertIn("Max-Age=0", cookies[1].split("; "))

    def test_deleting_the_account_clears_the_cookie_with_the_same_flags(self):
        with patch.dict(server.os.environ, {"BANK_PUBLIC_URL": "https://bank.example"}):
            cookie, csrf = self.login(DIAS)
            code, headers, _ = invoke("POST", "/api/account/delete", {"password": PASSWORD, "confirmation": "DELETE"},
                                      cookie=cookie, csrf=csrf)
        self.assertEqual(code, 200)
        self.assertEqual(headers["Set-Cookie"], "bank_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0; Secure")

    def test_log_hides_query_strings(self):
        handler = server.Handler.__new__(server.Handler)
        handler.client_address = ("127.0.0.1", 1)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            handler.log_message('"%s" %s', "GET /?reset_token=SECRET&card=4400430010421042 HTTP/1.1", "200")
        self.assertNotIn("SECRET", output.getvalue())
        self.assertNotIn("4400430010421042", output.getvalue())
        self.assertIn("GET /?[hidden] HTTP/1.1", output.getvalue())

    def test_negative_request_length_is_rejected(self):
        handler = server.Handler.__new__(server.Handler)
        handler.headers, handler.rfile = {"Content-Length": "-1"}, io.BytesIO(b"{}")
        with self.assertRaises(ValueError):
            handler.read_json()

    def test_env_example_lists_every_setting_without_secrets(self):
        lines = (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
        values = dict(line.split("=", 1) for line in lines if line and not line.startswith("#"))
        used = set(re.findall(r'environ\.get\("(BANK_\w+)"', (ROOT / "src" / "server.py").read_text(encoding="utf-8")))
        self.assertEqual(set(values), used)
        for name in ("BANK_RESET_RATE_KEY", "BANK_SMTP_USERNAME", "BANK_SMTP_PASSWORD", "BANK_PUBLIC_URL"):
            self.assertEqual(values[name], "", name)

    def test_gitignore_keeps_env_private_but_allows_the_example(self):
        lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn(".env", lines)
        self.assertGreater(lines.index("!.env.example"), max(lines.index(".env.*"), lines.index("*.env.*")))


if __name__ == "__main__":
    unittest.main()
