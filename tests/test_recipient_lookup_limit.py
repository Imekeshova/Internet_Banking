"""Limit on recipient checks by phone or card, using only temporary databases.

Run from the project folder:   python -m unittest tests.test_recipient_lookup_limit -v
"""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.test_bank import ARUZHAN, DIAS, invoke
import server

LOOKUP = "/api/recipient-lookup?card=4400430088218821"
UNKNOWN = "/api/recipient-lookup?card=4400430000000000"


class RecipientLookupLimit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for item in (
            patch.object(server, "DB_PATH", Path(temp.name) / "lookup.sqlite3"),
            patch.object(server, "PBKDF2_ROUNDS", 1_000),
            patch.object(server, "schedule_transfer"),
            patch.object(server, "schedule_scheduled_transfer"),
        ):
            item.start()
            self.addCleanup(item.stop)
        server.init_db()
        self.cookie, self.csrf = self.login(ARUZHAN)

    def login(self, email):
        code, headers, data = invoke("POST", "/api/login", {"email": email, "password": "DemoPass!23"})
        self.assertEqual(code, 200)
        return headers["Set-Cookie"].split(";", 1)[0], data["csrfToken"]

    def test_twenty_checks_a_minute_then_429_with_a_clear_message(self):
        per_minute = server.LOOKUP_LIMITS[0][1]
        for number in range(per_minute):
            path = LOOKUP if number % 2 else UNKNOWN  # found and not-found checks both count
            self.assertIn(invoke("GET", path, cookie=self.cookie)[0], (200, 404), number)
        code, _, data = invoke("GET", LOOKUP, cookie=self.cookie)
        self.assertEqual(code, 429)
        self.assertEqual(data["error"], server.LOOKUP_LIMITED_MESSAGE)
        self.assertNotIn("name", data)

    def test_the_limit_is_per_user(self):
        for _ in range(server.LOOKUP_LIMITS[0][1]):
            invoke("GET", LOOKUP, cookie=self.cookie)
        self.assertEqual(invoke("GET", LOOKUP, cookie=self.cookie)[0], 429)
        other_cookie, _ = self.login(DIAS)
        self.assertEqual(invoke("GET", "/api/recipient-lookup?card=4400430010421042", cookie=other_cookie)[0], 200)

    def test_minute_and_hour_windows(self):
        user_id, start = 999, 1_000_000.0
        for second in range(20):
            self.assertTrue(server.lookup_allowed(user_id, start + second))
        self.assertFalse(server.lookup_allowed(user_id, start + 30))
        self.assertTrue(server.lookup_allowed(user_id, start + 61), "a new minute allows checks again")
        moment = start + 61
        allowed = 21
        while allowed < 100:
            moment += 61
            for _ in range(20):
                if allowed < 100:
                    self.assertTrue(server.lookup_allowed(user_id, moment))
                    allowed += 1
        self.assertFalse(server.lookup_allowed(user_id, moment + 61), "100 checks within an hour are the maximum")
        self.assertTrue(server.lookup_allowed(user_id, start + 3600 + 62), "an hour later checks work again")

    def test_risk_preview_counts_too(self):
        for _ in range(server.LOOKUP_LIMITS[0][1]):
            invoke("GET", LOOKUP, cookie=self.cookie)
        body = {"fromAccountId": 1, "amount": "1500", "recipientCard": "4400430088218821"}
        self.assertEqual(invoke("POST", "/api/risk-check", body, cookie=self.cookie, csrf=self.csrf)[0], 429)

    def test_transfers_themselves_are_not_limited(self):
        for _ in range(server.LOOKUP_LIMITS[0][1]):
            invoke("GET", LOOKUP, cookie=self.cookie)
        body = {"requestId": "TR-" + "AB" * 16, "fromAccountId": 1, "amount": "1500", "recipientCard": "4400430088218821"}
        self.assertEqual(invoke("POST", "/api/transfers", body, cookie=self.cookie, csrf=self.csrf)[0], 202)

    def test_restart_starts_the_count_again(self):
        for _ in range(server.LOOKUP_LIMITS[0][1]):
            invoke("GET", LOOKUP, cookie=self.cookie)
        server.init_db()
        self.assertEqual(invoke("GET", LOOKUP, cookie=self.cookie)[0], 200)


if __name__ == "__main__":
    unittest.main()
