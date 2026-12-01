"""Term deposits: opening, interest, early and on-time closing, using only temporary databases.

Run from the project folder:   python -m unittest tests.test_deposits -v
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.test_bank import ARUZHAN, DIAS, KZT, invoke
from tests.test_scheduled import FrozenDateTime
import server

START = datetime(2026, 12, 1, 6, 0, tzinfo=timezone.utc)  # 11:00 in Kazakhstan (UTC+5)


class DepositChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for item in (
            patch.object(server, "DB_PATH", Path(temp.name) / "deposits.sqlite3"),
            patch.object(server, "PBKDF2_ROUNDS", 1_000),
            patch.object(FrozenDateTime, "current", START),
            patch.object(server, "datetime", FrozenDateTime),
        ):
            item.start()
            self.addCleanup(item.stop)
        server.init_db()
        with server.connect() as db:
            db.execute("UPDATE accounts SET balance_cents=? WHERE id=1", (100_000 * KZT,))
        self.cookie, self.csrf = self.login(ARUZHAN)
        self.sequence = 0

    def login(self, email):
        code, headers, data = invoke("POST", "/api/login", {"email": email, "password": "DemoPass!23"})
        self.assertEqual(code, 200)
        return headers["Set-Cookie"].split(";", 1)[0], data["csrfToken"]

    def balance(self, account_id=1):
        with server.connect() as db:
            return db.execute("SELECT balance_cents FROM accounts WHERE id=?", (account_id,)).fetchone()[0]

    def open(self, amount="50000", term=6, reference=None, account=1, cookie=None, csrf=None):
        if reference is None:
            self.sequence += 1
            reference = f"DP-{self.sequence:032X}"
        return invoke("POST", "/api/deposits", {"requestId": reference, "fromAccountId": account, "amount": amount,
                                                "termMonths": term},
                      cookie=cookie or self.cookie, csrf=csrf or self.csrf)

    def close(self, reference, cookie=None, csrf=None):
        return invoke("POST", f"/api/deposits/{reference}/close", {}, cookie=cookie or self.cookie, csrf=csrf or self.csrf)

    def move_clock(self, **delta):
        FrozenDateTime.current = FrozenDateTime.current + timedelta(**delta)
        self.cookie, self.csrf = self.login(ARUZHAN)  # sessions last 8 hours, so sign in again

    def test_opening_moves_money_from_the_account_and_sets_maturity(self):
        code, _, data = self.open("50000", 6)
        self.assertEqual(code, 201, data)
        self.assertEqual(self.balance(), 50_000 * KZT)
        self.assertEqual((data["principal"], data["rate"], data["termMonths"], data["status"]), (50000, 14.0, 6, "Active"))
        self.assertEqual(data["maturesAt"], "2027-06-01T06:00:00+00:00")
        self.assertEqual(data["accrued"], 0)
        # 50,000 KZT at 14% for 182 days = 3,490.41 KZT (rounded down to whole tiyn).
        self.assertEqual(data["expectedInterest"], 3490.41)

    def test_interest_grows_with_time_and_is_shown_in_the_list(self):
        reference = self.open("100000", 12)[2]["reference"]
        self.move_clock(days=73)  # one fifth of a year
        code, _, data = invoke("GET", "/api/deposits", cookie=self.cookie)
        self.assertEqual(code, 200)
        deposit = data["deposits"][0]
        self.assertEqual(deposit["reference"], reference)
        self.assertEqual(deposit["accrued"], 3000.0)  # 100,000 × 15% × 73/365
        self.assertEqual(data["totals"], {"activePrincipal": 100000.0, "accrued": 3000.0})
        self.assertEqual([p["termMonths"] for p in data["products"]], [3, 6, 12])

    def test_closing_early_returns_the_amount_without_interest(self):
        reference = self.open("40000", 3)[2]["reference"]
        self.move_clock(days=30)
        code, _, data = self.close(reference)
        self.assertEqual(code, 200, data)
        self.assertEqual((data["status"], data["payout"], data["accrued"]), ("Closed", 40000.0, 0))
        self.assertEqual(self.balance(), 100_000 * KZT)
        with server.connect() as db:
            detail = db.execute("SELECT details FROM audit_logs WHERE action='Deposit closed'").fetchone()[0]
        self.assertEqual(detail, "Closed deposit early; 40,000.00 KZT was returned without interest.")

    def test_closing_after_maturity_pays_full_interest_once(self):
        reference = self.open("10000", 3)[2]["reference"]
        self.move_clock(days=200)  # long after maturity: interest stops at the maturity date
        code, _, data = self.close(reference)
        self.assertEqual(code, 200, data)
        # 10,000 KZT at 13% for 90 days (1 Dec 2026 – 1 Mar 2027) = 320.54 KZT.
        self.assertEqual(data["payout"], 10320.54)
        self.assertEqual(self.balance(), 100_000 * KZT + 320_54)
        code, _, data = self.close(reference)
        self.assertEqual((code, data["error"]), (409, "This deposit is already closed"))
        self.assertEqual(self.balance(), 100_000 * KZT + 320_54, "A second close must not pay twice")

    def test_repeated_request_with_same_reference_does_not_debit_twice(self):
        first = self.open("20000", 6, reference="DP-" + "A" * 32)
        again = self.open("20000", 6, reference="DP-" + "A" * 32)
        self.assertEqual((first[0], again[0]), (201, 200))
        self.assertEqual(first[2]["reference"], again[2]["reference"])
        self.assertEqual(self.balance(), 80_000 * KZT)
        code, _, data = self.open("25000", 6, reference="DP-" + "A" * 32)
        self.assertEqual((code, data["error"]), (409, "This deposit reference is already used for different details"))

    def test_invalid_deposits_are_rejected_without_moving_money(self):
        cases = (
            ({"amount": "999.99"}, "Minimum deposit is 1,000 KZT"),
            ({"amount": "100000.01"}, "Insufficient funds"),
            ({"term": 9}, "Choose a deposit term of 3, 6 or 12 months"),
            ({"term": "6"}, "Choose a deposit term of 3, 6 or 12 months"),
            ({"term": True}, "Choose a deposit term of 3, 6 or 12 months"),
            ({"account": 2}, "Account is no longer available"),
            ({"reference": "DP-123"}, "Deposit reference is invalid. Please start again"),
            ({"amount": "-5"}, "Enter a positive amount with up to 2 decimal places"),
        )
        for overrides, message in cases:
            code, _, data = self.open(**overrides)
            self.assertEqual((code, data["error"]), (400, message), overrides)
        self.assertEqual(self.balance(), 100_000 * KZT)
        with server.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM deposits").fetchone()[0], 0)

    def test_customers_cannot_see_or_close_each_others_deposits(self):
        reference = self.open("15000", 3)[2]["reference"]
        dias_cookie, dias_csrf = self.login(DIAS)
        self.assertEqual(invoke("GET", "/api/deposits", cookie=dias_cookie)[2]["deposits"], [])
        code, _, data = self.close(reference, cookie=dias_cookie, csrf=dias_csrf)
        self.assertEqual((code, data["error"]), (404, "Deposit not found"))
        self.assertEqual(invoke("GET", "/api/deposits")[0], 401)
        self.assertEqual(invoke("POST", f"/api/deposits/{reference}/close", {}, cookie=self.cookie)[0], 403,
                         "Closing requires the CSRF token")

    def test_account_shows_money_kept_on_deposits(self):
        self.open("30000", 12)
        accounts = invoke("GET", "/api/accounts", cookie=self.cookie)[2]
        self.assertEqual((accounts[0]["balance"], accounts[0]["onDeposits"]), (70000.0, 30000.0))

    def test_end_of_month_maturity_uses_last_day_of_shorter_month(self):
        start = datetime(2027, 8, 31, 4, 0, tzinfo=timezone.utc)
        self.assertEqual(server.add_months(start, 6).isoformat(), "2028-02-29T04:00:00+00:00")
        self.assertEqual(server.add_months(start, 3).isoformat(), "2027-11-30T04:00:00+00:00")

    def test_deleting_the_customer_also_removes_their_deposits(self):
        self.open("5000", 3)
        code, _, _ = invoke("POST", "/api/account/delete", {"password": "DemoPass!23", "confirmation": "DELETE"},
                            cookie=self.cookie, csrf=self.csrf)
        self.assertEqual(code, 200)
        with server.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM deposits").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
