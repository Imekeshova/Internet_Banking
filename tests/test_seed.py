"""Demo data and ledger reconciliation, using only temporary databases.

Run from the repository root:   python -m unittest tests.test_seed -v
"""
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from tests.test_bank import AMINA, ARUZHAN, DIAS, KZT, invoke
import server
from seed.seed import ACCOUNTS, USERS


class SeedAndLedgerChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for item in (
            patch.object(server, "DB_PATH", Path(temp.name) / "seed.sqlite3"),
            patch.object(server, "PBKDF2_ROUNDS", 1_000),
            patch.object(server, "schedule_transfer"),
            patch.object(server, "schedule_scheduled_transfer"),
        ):
            item.start()
            self.addCleanup(item.stop)
        server.init_db()

    def login(self, email):
        code, headers, data = invoke("POST", "/api/login", {"email": email, "password": "DemoPass!23"})
        self.assertEqual(code, 200)
        return headers["Set-Cookie"].split(";", 1)[0], data["csrfToken"]

    def rows(self, sql, *values):
        with server.connect() as db:
            return [tuple(row) for row in db.execute(sql, values)]

    def assert_reconciled(self):
        with server.connect() as db:
            differences = {row["account_id"]: row["difference_cents"] for row in server.reconcile_balances(db)}
        self.assertTrue(differences)
        self.assertEqual(set(differences.values()), {0}, differences)

    def test_empty_database_gets_complete_demo_users(self):
        users = self.rows("SELECT email,phone_number,role FROM users")
        self.assertTrue(12 <= len(users) <= 15)
        phones = [phone for _, phone, _ in users]
        self.assertEqual(len(set(phones)), len(users))
        self.assertTrue(all(phone == server.normalize_phone(phone) for phone in phones))
        self.assertEqual([email for email, _, role in users if role == "admin"], [ARUZHAN])
        for _, _, email, _ in USERS:
            self.login(email)
        owners = [owner for _, owner, *_ in ACCOUNTS]
        self.assertTrue(1 <= sum(owners.count(user) == 2 for user in set(owners)) <= 2)

    def test_cards_are_unique_and_never_valid_real_card_numbers(self):
        cards = [card for (card,) in self.rows("SELECT card_number FROM accounts")]
        self.assertEqual(len(set(cards)), len(ACCOUNTS))
        self.assertTrue(server.passes_luhn("4111111111111111"), "The check itself must recognize a valid number")
        for card in cards:
            self.assertRegex(card, r"^4400\d{12}$")
            self.assertFalse(server.passes_luhn(card), card)
        with server.connect() as db:
            self.assertFalse(any(server.passes_luhn(server.new_card_number(db)) for _ in range(100)))

    def test_history_covers_weeks_and_every_outcome(self):
        statuses = dict(self.rows("SELECT status,COUNT(*) FROM transfers GROUP BY status"))
        self.assertTrue(statuses["Completed"] >= 30 and 1 <= statuses["Failed"] <= 2)
        self.assertEqual(set(statuses), {"Completed", "Failed"})
        self.assertEqual(dict(self.rows("SELECT status,COUNT(*) FROM scheduled_transfers GROUP BY status")),
                         {"Scheduled": 3, "Cancelled": 1})
        flagged = self.rows("SELECT request_id FROM transfers WHERE risk_score>0")
        self.assertEqual(len(flagged), 2)
        self.assertEqual(len(self.rows("SELECT id FROM audit_logs WHERE action='Transfer flagged as suspicious'")), 2)
        current = datetime.now(timezone.utc)
        created = [datetime.fromisoformat(value) for (value,) in self.rows("SELECT created_at FROM transfers")]
        self.assertTrue(42 <= (current - min(created)).days <= 56)
        self.assertTrue(max(created) < current)
        self.assertTrue(all(datetime.fromisoformat(value) > current for (value,) in self.rows(
            "SELECT scheduled_for FROM scheduled_transfers WHERE status='Scheduled'")))

    def test_restart_adds_nothing(self):
        tables = ("users", "accounts", "transfers", "scheduled_transfers", "ledger_entries", "audit_logs")
        before = {table: self.rows(f"SELECT * FROM {table}") for table in tables}
        server.init_db()
        self.assertEqual({table: self.rows(f"SELECT * FROM {table}") for table in tables}, before)

    def test_failed_seed_leaves_database_empty_and_can_be_repeated(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(server, "DB_PATH", Path(directory) / "retry.sqlite3"):
            with patch.object(server, "assess_risk", side_effect=RuntimeError("stop")), self.assertRaises(RuntimeError):
                server.init_db()
            self.assertEqual(self.rows("SELECT COUNT(*) FROM users"), [(0,)])
            server.init_db()
            self.assertEqual(self.rows("SELECT COUNT(*) FROM users"), [(len(USERS),)])

    def test_every_demo_account_reconciles(self):
        self.assert_reconciled()
        openings = dict(self.rows("SELECT account_id,amount_cents FROM ledger_entries WHERE entry_type='opening'"))
        self.assertEqual(openings, {account[0]: account[4] * KZT for account in ACCOUNTS})
        # Independent check from the transfers table: opening + completed in - completed out = balance.
        for account_id, balance in self.rows("SELECT id,balance_cents FROM accounts"):
            moved = self.rows("""SELECT COALESCE(SUM(CASE WHEN recipient_account_id=? THEN amount_cents ELSE -amount_cents END),0)
                FROM transfers WHERE status='Completed' AND ? IN (sender_account_id,recipient_account_id)""",
                              account_id, account_id)[0][0]
            self.assertEqual(openings[account_id] + moved, balance, f"account {account_id}")

    def test_reconciliation_detects_a_changed_balance(self):
        with server.connect() as db:
            db.execute("UPDATE accounts SET balance_cents=balance_cents+1 WHERE id=3")
            wrong = {r["account_id"]: r["difference_cents"] for r in server.reconcile_balances(db) if r["difference_cents"]}
        self.assertEqual(wrong, {3: 1})

    def test_immediate_scheduled_and_failed_transfers_stay_reconciled(self):
        cookie, csrf = self.login(ARUZHAN)
        for reference, amount in (("TR-" + "A" * 32, "1500"), ("TR-" + "B" * 32, "900000")):
            code, _, _ = invoke("POST", "/api/transfers", {"requestId": reference, "fromAccountId": 1, "toAccountId": 2,
                                                           "amount": amount}, cookie=cookie, csrf=csrf)
            self.assertEqual(code, 202)
            server.process_transfer(reference)
            server.process_transfer(reference)
        entries = self.rows("SELECT account_id,amount_cents,entry_type FROM ledger_entries WHERE transfer_id=? ORDER BY id", "TR-" + "A" * 32)
        self.assertEqual(entries, [(1, -150_000, "transfer_out"), (2, 150_000, "transfer_in")])
        self.assertEqual(self.rows("SELECT 1 FROM ledger_entries WHERE transfer_id=?", "TR-" + "B" * 32), [])
        due = "TR-DE50" + "1".zfill(28)
        with server.connect() as db:
            db.execute("UPDATE scheduled_transfers SET scheduled_for='2026-01-01T00:00:00+00:00' WHERE request_id=?", (due,))
        server.process_scheduled_transfer(due)
        self.assertEqual(len(self.rows("SELECT 1 FROM ledger_entries WHERE transfer_id=?", due)), 2)
        self.assert_reconciled()

    def test_deposits_and_registration_stay_reconciled(self):
        cookie, csrf = self.login(ARUZHAN)
        reference = "DP-" + "C" * 32
        code, _, _ = invoke("POST", "/api/deposits", {"requestId": reference, "fromAccountId": 1, "amount": "5000",
                                                      "termMonths": 3}, cookie=cookie, csrf=csrf)
        self.assertEqual(code, 201)
        self.assert_reconciled()
        with server.connect() as db:  # already matured: interest is paid too
            db.execute("UPDATE deposits SET opened_at='2026-01-01T00:00:00+00:00',matures_at='2026-04-01T00:00:00+00:00'")
        self.assertEqual(invoke("POST", f"/api/deposits/{reference}/close", {}, cookie=cookie, csrf=csrf)[0], 200)
        code, _, _ = invoke("POST", "/api/register", {"name": "New User", "email": "new@example.test",
                                                      "password": "CorrectHorse12", "passwordConfirmation": "CorrectHorse12"})
        self.assertEqual(code, 200)
        self.assertEqual(self.rows("SELECT amount_cents FROM ledger_entries WHERE entry_type LIKE 'deposit%' ORDER BY id")[0], (-500_000,))
        self.assertEqual(self.rows("SELECT COUNT(*) FROM ledger_entries WHERE entry_type='opening'"), [(len(ACCOUNTS) + 1,)])
        self.assert_reconciled()

    def test_deleting_a_customer_keeps_other_ledgers_reconciled(self):
        cookie, csrf = self.login(DIAS)
        code, _, _ = invoke("POST", "/api/account/delete", {"password": "DemoPass!23", "confirmation": "DELETE"},
                            cookie=cookie, csrf=csrf)
        self.assertEqual(code, 200)
        self.assertEqual(self.rows("SELECT 1 FROM ledger_entries WHERE account_id=2"), [])
        self.assert_reconciled()
        server.init_db()
        self.assert_reconciled()

    def test_database_without_ledger_is_filled_without_changing_balances(self):
        cookie, csrf = self.login(AMINA)
        invoke("POST", "/api/deposits", {"requestId": "DP-" + "D" * 32, "fromAccountId": 3, "amount": "2000",
                                         "termMonths": 6}, cookie=cookie, csrf=csrf)
        balances = self.rows("SELECT id,balance_cents FROM accounts ORDER BY id")
        original = self.rows("SELECT account_id,amount_cents,entry_type FROM ledger_entries ORDER BY 1,2,3")
        with server.connect() as db:
            db.execute("DROP TABLE ledger_entries")
        server.init_db()
        self.assertEqual(self.rows("SELECT id,balance_cents FROM accounts ORDER BY id"), balances)
        self.assertEqual(self.rows("SELECT account_id,amount_cents,entry_type FROM ledger_entries ORDER BY 1,2,3"), original)
        self.assert_reconciled()

    def test_database_rejects_impossible_ledger_entries(self):
        with server.connect() as db:
            for amount, kind in ((-1, "transfer_in"), (1, "transfer_out"), (0, "deposit_open"), (5, "bonus"), (5, "opening")):
                with self.subTest(kind=kind), self.assertRaises(sqlite3.IntegrityError):
                    server.add_ledger_entry(db, 1, amount, kind)


if __name__ == "__main__":
    unittest.main()
