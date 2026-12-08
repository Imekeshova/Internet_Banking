"""Administrator user management: create, edit, block, unblock and delete, using only temporary databases.

Run from the repository root:   python -m unittest tests.test_admin_crud -v
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.test_bank import ARUZHAN, DIAS, invoke
import server

PASSWORD = "DemoPass!23"
NEW = {"name": "Erlan S.", "email": "erlan@example.test", "phone": "+7 701 555 44 33", "role": "customer",
       "password": "TemporaryPass1"}


class AdminUserManagementChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for item in (
            patch.object(server, "DB_PATH", Path(temp.name) / "crud.sqlite3"),
            patch.object(server, "PBKDF2_ROUNDS", 1_000),
            patch.object(server, "schedule_transfer"),
            patch.object(server, "schedule_scheduled_transfer"),
        ):
            item.start()
            self.addCleanup(item.stop)
        server.init_db()
        self.admin = self.login(ARUZHAN)

    def login(self, email, password=PASSWORD, expect=200):
        code, headers, data = invoke("POST", "/api/login", {"email": email, "password": password})
        self.assertEqual(code, expect, data)
        return (headers["Set-Cookie"].split(";", 1)[0], data["csrfToken"]) if code == 200 else data

    def post(self, path, body=None, session=None):
        cookie, csrf = session or self.admin
        return invoke("POST", path, body or {}, cookie=cookie, csrf=csrf)

    def create(self, **changes):
        return self.post("/api/admin/users", {**NEW, **changes})

    def user_id(self, email):
        with server.connect() as db:
            return db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()[0]

    def rows(self, sql, *values):
        with server.connect() as db:
            return [tuple(row) for row in db.execute(sql, values)]

    def reconciled(self):
        with server.connect() as db:
            return all(row["difference_cents"] == 0 for row in server.reconcile_balances(db))

    # ---------- access ----------
    def test_only_an_administrator_with_a_valid_token_can_manage_users(self):
        dias = self.login(DIAS)
        paths = ("/api/admin/users", "/api/admin/users/2", "/api/admin/users/2/block", "/api/admin/users/2/unblock",
                 "/api/admin/users/2/delete")
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(invoke("POST", path, NEW)[0], 401)
                self.assertEqual(invoke("POST", path, NEW, cookie=self.admin[0])[0], 403, "The CSRF token is required")
                self.assertEqual(self.post(path, NEW, dias), (403, self.post(path, NEW, dias)[1], {"error": "Administrator access is required"}))
        self.assertEqual(self.rows("SELECT COUNT(*) FROM users WHERE email=?", NEW["email"]), [(0,)])
        self.assertEqual(self.rows("SELECT blocked_at FROM users WHERE id=2"), [(None,)])
        for path in ("/api/admin/users/2/rename", "/api/admin/users/abc", "/api/admin/users/2/block/extra"):
            self.assertEqual(self.post(path)[0], 404, path)

    # ---------- create ----------
    def test_created_customer_gets_an_empty_account_and_can_sign_in(self):
        code, _, user = self.create()
        self.assertEqual(code, 201, user)
        self.assertEqual((user["name"], user["email"], user["phone"], user["role"], user["blocked"], user["canDelete"]),
                         ("Erlan S.", "erlan@example.test", "+77015554433", "customer", False, True))
        self.assertRegex(user["accounts"][0]["cardMasked"], r"^4400 •••• •••• \d{4}$")
        self.assertNotIn("password", str(user))
        self.assertEqual(self.rows("SELECT balance_cents FROM accounts WHERE owner_user_id=?", user["id"]), [(0,)])
        self.assertTrue(self.reconciled())
        session = self.login(NEW["email"], NEW["password"])
        self.assertEqual(invoke("GET", "/api/profile", cookie=session[0])[2]["role"], "customer")
        self.assertEqual(self.rows("SELECT details FROM audit_logs WHERE action='User created'"), [("Created Erlan S. as customer.",)])

    def test_create_rejects_bad_and_duplicate_details(self):
        cases = (({"name": "E"}, 400, "Name must be between 2 and 80 characters"),
                 ({"email": "not-an-email"}, 400, "Enter a valid email address"),
                 ({"password": "short"}, 400, "Password must be 12–128 characters"),
                 ({"role": "owner"}, 400, "Choose a valid role"),
                 ({"phone": "12345"}, 400, "Enter a valid Kazakhstan phone number"),
                 ({"email": DIAS.upper()}, 409, "An account with this email already exists"),
                 ({"phone": "8 701 200 88 21"}, 409, "This phone number is already linked to another account"))
        before = self.rows("SELECT COUNT(*) FROM users")
        for changes, status, message in cases:
            with self.subTest(changes=changes):
                code, _, data = self.create(**changes)
                self.assertEqual((code, data), (status, {"error": message}))
        self.assertEqual(self.rows("SELECT COUNT(*) FROM users"), before)

    def test_administrator_can_create_another_administrator(self):
        code, _, user = self.create(role="admin")
        self.assertEqual((code, user["role"]), (201, "admin"))
        session = self.login(NEW["email"], NEW["password"])
        self.assertEqual(invoke("GET", "/api/admin/users", cookie=session[0])[0], 200)

    # ---------- update ----------
    def test_update_changes_name_phone_and_role_but_not_email(self):
        dias = self.user_id(DIAS)
        session = self.login(DIAS)
        code, _, user = self.post(f"/api/admin/users/{dias}", {"name": "Dias Tulegenov", "phone": "", "role": "admin",
                                                               "email": "stolen@example.test"})
        self.assertEqual(code, 200, user)
        self.assertEqual((user["name"], user["phone"], user["role"], user["email"]), ("Dias Tulegenov", None, "admin", DIAS))
        self.assertEqual(self.rows("SELECT DISTINCT c.name FROM customers c JOIN accounts a ON a.customer_id=c.id WHERE a.owner_user_id=?",
                                   dias), [("Dias Tulegenov",)], "Transfers show the new name too")
        self.assertEqual(invoke("GET", "/api/admin/users", cookie=session[0])[0], 200, "A new role applies to an open session")
        self.assertEqual(self.rows("SELECT details FROM audit_logs WHERE action='User updated'"),
                         [("Updated Dias Tulegenov: name, phone number, role.",)])

    def test_update_rejects_unknown_users_bad_roles_and_taken_phones(self):
        self.assertEqual(self.post("/api/admin/users/999", {"name": "Nobody", "role": "customer"})[0], 404)
        self.assertEqual(self.post(f"/api/admin/users/{self.user_id(DIAS)}", {"name": "Dias T.", "role": "root"})[2],
                         {"error": "Choose a valid role"})
        code, _, data = self.post(f"/api/admin/users/{self.user_id(DIAS)}", {"name": "Dias T.", "role": "customer",
                                                                            "phone": "+77013003307"})
        self.assertEqual((code, data), (409, {"error": "This phone number is already linked to another account"}))

    def test_administrator_cannot_lock_themselves_out(self):
        me = self.user_id(ARUZHAN)
        for path, body in ((f"/api/admin/users/{me}", {"name": "Aruzhan S.", "role": "customer"}),
                           (f"/api/admin/users/{me}/block", {}), (f"/api/admin/users/{me}/delete", {})):
            code, _, data = self.post(path, body)
            self.assertEqual((code, data), (400, {"error": "You cannot block, delete or remove the role of your own account"}))
        code, _, user = self.post(f"/api/admin/users/{me}", {"name": "Aruzhan Serikova", "role": "admin"})
        self.assertEqual((code, user["name"], user["role"]), (200, "Aruzhan Serikova", "admin"), "Own name may change")

    # ---------- block ----------
    def test_blocking_signs_out_stops_sign_in_and_keeps_money_and_history(self):
        dias = self.user_id(DIAS)
        session = self.login(DIAS)
        balances = self.rows("SELECT id,balance_cents FROM accounts ORDER BY id")
        history = self.rows("SELECT COUNT(*) FROM transfers")
        code, _, user = self.post(f"/api/admin/users/{dias}/block")
        self.assertEqual((code, user["blocked"]), (200, True))
        self.assertEqual(invoke("GET", "/api/accounts", cookie=session[0])[0], 401, "The open session ends at once")
        self.assertEqual(self.login(DIAS, expect=403), {"error": "This account is blocked. Contact the bank"})
        self.assertEqual(self.login(DIAS, "wrong", expect=401), {"error": "Email or password is incorrect"},
                         "A wrong password does not reveal that the account is blocked")
        self.assertEqual(self.rows("SELECT id,balance_cents FROM accounts ORDER BY id"), balances)
        self.assertEqual(self.rows("SELECT COUNT(*) FROM transfers"), history)
        self.assertTrue(self.reconciled())

    def test_a_blocked_user_session_is_refused_even_if_it_was_not_deleted(self):
        cookie, _ = self.login(DIAS)
        with server.connect() as db:  # for example, a session created at the same moment as the block
            db.execute("UPDATE users SET blocked_at='2026-12-08T10:00:00+00:00' WHERE email=?", (DIAS,))
        self.assertEqual(invoke("GET", "/api/accounts", cookie=cookie)[0], 401)
        self.assertEqual(invoke("GET", "/api/session", cookie=cookie)[2], {"authenticated": False})

    def test_blocked_customer_cannot_receive_new_transfers(self):
        self.post(f"/api/admin/users/{self.user_id(DIAS)}/block")
        amina = self.login("amina@example.test")
        cookie, csrf = amina
        names = [r["name"] for r in invoke("GET", "/api/recipients", cookie=cookie)[2]]
        self.assertNotIn("Dias T.", names)
        for query in ("phone=%2B77012008821", "card=4400430088218821"):
            self.assertEqual(invoke("GET", f"/api/recipient-lookup?{query}", cookie=cookie)[0], 404, query)
        for number, target in enumerate(({"recipientPhone": "+77012008821"}, {"recipientCard": "4400430088218821"},
                                         {"toAccountId": 2}), start=1):
            code, _, _ = invoke("POST", "/api/transfers", {"requestId": f"TR-{number:032X}", "fromAccountId": 3,
                                                           "amount": "500", **target}, cookie=cookie, csrf=csrf)
            self.assertEqual(code, 400, target)

    def test_blocking_cancels_own_schedules_and_stops_incoming_ones(self):
        due = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
        cookie, csrf = self.login(DIAS)
        self.assertEqual(invoke("POST", "/api/scheduled", {"requestId": "TR-" + "A" * 32, "fromAccountId": 2, "toAccountId": 3,
                                                           "amount": "500", "scheduledFor": due}, cookie=cookie, csrf=csrf)[0], 201)
        incoming = "TR-DE50" + "1".zfill(28)  # seeded: Aruzhan pays Amina (account 3)
        self.post(f"/api/admin/users/{self.user_id('amina@example.test')}/block")
        self.post(f"/api/admin/users/{self.user_id(DIAS)}/block")
        self.assertEqual(self.rows("SELECT status FROM scheduled_transfers WHERE request_id=?", "TR-" + "A" * 32), [("Cancelled",)])
        before = self.rows("SELECT id,balance_cents FROM accounts ORDER BY id")
        with server.connect() as db:
            db.execute("UPDATE scheduled_transfers SET scheduled_for='2026-01-01T00:00:00+00:00' WHERE request_id=?", (incoming,))
        server.process_scheduled_transfer(incoming)
        self.assertEqual(self.rows("SELECT status,failure_reason FROM scheduled_transfers WHERE request_id=?", incoming),
                         [("Failed", "Account is no longer available")])
        self.assertEqual(self.rows("SELECT id,balance_cents FROM accounts ORDER BY id"), before)
        self.assertIn("1 scheduled transfers cancelled", self.rows(
            "SELECT details FROM audit_logs WHERE action='User blocked' ORDER BY id DESC LIMIT 1")[0][0])

    def test_blocked_user_cannot_change_or_reset_the_password(self):
        self.post(f"/api/admin/users/{self.user_id(DIAS)}/block")
        code, _, data = invoke("POST", "/api/password/change", {"email": DIAS, "oldPassword": PASSWORD,
                                                                "newPassword": "AnotherPass123", "passwordConfirmation": "AnotherPass123"})
        self.assertEqual((code, data), (403, {"error": "This account is blocked. Contact the bank"}))
        token = "T" * 43
        with server.connect() as db:
            db.execute("INSERT INTO password_reset_tokens(user_id,token_hash,created_at,expires_at) VALUES(?,?,1,99999999999)",
                       (self.user_id(DIAS), server.hashlib.sha256(token.encode()).hexdigest()))
        code, _, _ = invoke("POST", "/api/password/reset", {"token": token, "newPassword": "AnotherPass123",
                                                            "passwordConfirmation": "AnotherPass123"})
        self.assertEqual(code, 400)
        self.assertEqual(self.login(DIAS, expect=403)["error"], "This account is blocked. Contact the bank")

    def test_unblocking_lets_the_user_sign_in_again(self):
        dias = self.user_id(DIAS)
        self.post(f"/api/admin/users/{dias}/block")
        self.assertEqual(self.post(f"/api/admin/users/{dias}/block")[2], {"error": "This user is already blocked"})
        code, _, user = self.post(f"/api/admin/users/{dias}/unblock")
        self.assertEqual((code, user["blocked"]), (200, False))
        self.login(DIAS)
        self.assertEqual(self.post(f"/api/admin/users/{dias}/unblock")[2], {"error": "This user is not blocked"})
        self.assertEqual([row[0] for row in self.rows("SELECT action FROM audit_logs WHERE action LIKE 'User %blocked' ORDER BY id")],
                         ["User blocked", "User unblocked"])

    # ---------- delete ----------
    def test_user_with_money_or_history_is_blocked_not_deleted(self):
        for email in (DIAS, "kamila@example.test"):
            code, _, data = self.post(f"/api/admin/users/{self.user_id(email)}/delete")
            self.assertEqual((code, data), (409, {"error": "This user has money, transfers or deposits. Block the user instead"}))
        users = {user["email"]: user["canDelete"] for user in invoke("GET", "/api/admin/users", cookie=self.admin[0])[2]}
        self.assertFalse(any(users.values()), "Every demo user has history")

    def test_only_money_makes_an_unused_account_undeletable(self):
        user = self.create()[2]
        with server.connect() as db:
            db.execute("UPDATE accounts SET balance_cents=100 WHERE owner_user_id=?", (user["id"],))
        self.assertEqual(self.post(f"/api/admin/users/{user['id']}/delete")[0], 409)

    def test_deleting_a_user_without_history_removes_everything_of_theirs(self):
        user = self.create()[2]
        self.login(NEW["email"], NEW["password"])  # leaves a session and a sign-in audit entry behind
        code, _, data = self.post(f"/api/admin/users/{user['id']}/delete")
        self.assertEqual((code, data), (200, {"ok": True, "id": user["id"]}))
        for table, column in (("users", "id"), ("accounts", "owner_user_id"), ("sessions", "user_id"), ("audit_logs", "actor_user_id")):
            self.assertEqual(self.rows(f"SELECT COUNT(*) FROM {table} WHERE {column}=?", user["id"]), [(0,)], table)
        self.assertEqual(self.rows("SELECT COUNT(*) FROM customers WHERE name='Erlan S.'"), [(0,)])
        self.assertEqual(self.rows("PRAGMA foreign_key_check"), [])
        self.assertTrue(self.reconciled())
        self.login(NEW["email"], NEW["password"], expect=401)
        self.assertEqual(self.rows("SELECT details FROM audit_logs WHERE action='User deleted'"),
                         [("Deleted Erlan S., who had no money, transfers or deposits.",)])
        self.assertEqual(self.create()[0], 201, "The email and phone can be used again")

    def test_list_and_summary_show_blocked_users(self):
        self.post(f"/api/admin/users/{self.user_id(DIAS)}/block")
        users = invoke("GET", "/api/admin/users", cookie=self.admin[0])[2]
        self.assertEqual([user["email"] for user in users if user["blocked"]], [DIAS])
        self.assertEqual(invoke("GET", "/api/admin/summary", cookie=self.admin[0])[2]["blocked"], 1)

    def test_old_database_gets_the_new_column_without_losing_users(self):
        with server.connect() as db:
            db.execute("ALTER TABLE users DROP COLUMN blocked_at")
            count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        server.init_db()
        self.assertEqual(self.rows("SELECT COUNT(*),COUNT(blocked_at) FROM users"), [(count, 0)])


if __name__ == "__main__":
    unittest.main()
