"""Admin search over users, transfers and deposits in one field, using only temporary databases.

Run from the repository root:   python -m unittest tests.test_admin_search -v
"""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from tests.test_bank import ARUZHAN, DIAS, invoke
import server

PASSWORD = "DemoPass!23"


class AdminSearchChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for item in (
            patch.object(server, "DB_PATH", Path(temp.name) / "search.sqlite3"),
            patch.object(server, "PBKDF2_ROUNDS", 1_000),
            patch.object(server, "schedule_transfer"),
            patch.object(server, "schedule_scheduled_transfer"),
        ):
            item.start()
            self.addCleanup(item.stop)
        server.init_db()
        self.admin = self.login(ARUZHAN)

    def login(self, email):
        code, headers, data = invoke("POST", "/api/login", {"email": email, "password": PASSWORD})
        self.assertEqual(code, 200)
        return headers["Set-Cookie"].split(";", 1)[0], data["csrfToken"]

    def search(self, query, session=None, expect=200):
        code, _, data = invoke("GET", "/api/admin/search?" + urlencode({"q": query}), cookie=(session or self.admin)[0])
        self.assertEqual(code, expect, data)
        return data

    def names(self, query):
        return [user["name"] for user in self.search(query)["users"]["items"]]

    def open_deposit(self, session, account, amount="2000", term=6, reference="DP-" + "A" * 32):
        code, _, data = invoke("POST", "/api/deposits", {"requestId": reference, "fromAccountId": account, "amount": amount,
                                                         "termMonths": term}, cookie=session[0], csrf=session[1])
        self.assertEqual(code, 201, data)
        return data["reference"]

    def test_only_the_administrator_can_search(self):
        self.assertEqual(invoke("GET", "/api/admin/search?q=dias")[0], 401)
        self.search("dias", self.login(DIAS), expect=403)

    def test_query_must_be_2_to_100_characters(self):
        for query in ("", " ", "d", " d ", "a" * 101):
            self.assertEqual(self.search(query, expect=400), {"error": "Enter 2 to 100 characters to search"}, query)
        self.assertEqual(self.search("  di  ")["query"], "di", "Spaces around the query are ignored")

    def test_one_query_returns_all_three_groups(self):
        data = self.search("dias")
        self.assertEqual(set(data), {"query", "limit", "users", "transfers", "deposits"})
        self.assertEqual(self.names("DIAS"), ["Dias T."])
        self.assertGreater(data["transfers"]["total"], 0)
        self.assertTrue(all("Dias T." in (item["from"], item["to"]) for item in data["transfers"]["items"]))
        self.assertEqual(data["deposits"], {"total": 0, "items": []})

    def test_users_are_found_by_email_phone_card_and_account(self):
        for query in ("dias@example", "+7 701 200 88 21", "87012008821", "7012008821", "4400 4300 8821 8821", "8821"):
            self.assertIn("Dias T.", self.names(query), query)
        self.assertEqual(self.names("123"), [], "Short numbers do not match inside phone or card numbers")

    def test_results_never_show_full_cards_or_password_hashes(self):
        data = self.search("4400430088218821")
        text = json.dumps({key: data[key] for key in ("users", "transfers", "deposits")}, ensure_ascii=False)  # not the echoed query
        self.assertNotIn("4400430088218821", text)
        self.assertNotIn("4400 4300 8821 8821", text)
        self.assertIn("4400 •••• •••• 8821", text)
        self.assertNotIn("pbkdf2", text)

    def test_transfers_match_the_transfer_list_search(self):
        for query in ("Ноутбук", "нОУТБУК", "TR-DE30", "Timur"):
            found = self.search(query)["transfers"]
            listed = invoke("GET", "/api/admin/transfers?" + urlencode({"q": query}), cookie=self.admin[0])[2]
            self.assertEqual(found["total"], listed["total"], query)
            self.assertEqual(found["items"], listed["transfers"][:10], query)

    def test_each_group_shows_at_most_ten_but_counts_everything(self):
        data = self.search("example.test")
        self.assertEqual(data["limit"], 10)
        with server.connect() as db:
            users = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        self.assertEqual((data["users"]["total"], len(data["users"]["items"])), (users, 10))
        transfers = self.search("TR-DE30")["transfers"]
        self.assertGreater(transfers["total"], 10)
        self.assertEqual(len(transfers["items"]), 10)

    def test_deposits_are_found_by_reference_owner_account_and_status(self):
        dias = self.login(DIAS)
        reference = self.open_deposit(dias, 2)
        for query in (reference, reference.lower(), "Dias T.", "dias@example.test", "KZ•• 8821", "8821", "active"):
            items = self.search(query)["deposits"]["items"]
            self.assertEqual([item["reference"] for item in items], [reference], query)
        item = self.search(reference)["deposits"]["items"][0]
        self.assertEqual((item["owner"], item["ownerEmail"], item["principal"], item["termMonths"], item["status"]),
                         ("Dias T.", DIAS, 2000.0, 6, "Active"))
        invoke("POST", f"/api/deposits/{reference}/close", {}, cookie=dias[0], csrf=dias[1])
        self.assertEqual(self.search("closed")["deposits"]["items"][0]["status"], "Closed")
        self.assertEqual(self.search("active")["deposits"]["total"], 0)

    def test_blocked_users_are_found_and_marked(self):
        with server.connect() as db:
            dias = db.execute("SELECT id FROM users WHERE email=?", (DIAS,)).fetchone()[0]
        invoke("POST", f"/api/admin/users/{dias}/block", {}, cookie=self.admin[0], csrf=self.admin[1])
        user = self.search("dias")["users"]["items"][0]
        self.assertEqual((user["name"], user["blocked"]), ("Dias T.", True))

    def test_special_characters_are_plain_text(self):
        for query in ("% OR 1=1", "'; DROP TABLE users; --", "_%"):
            data = self.search(query)
            self.assertEqual((data["users"]["total"], data["transfers"]["total"], data["deposits"]["total"]), (0, 0, 0), query)
        with server.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM users").fetchone()[0], 14)


if __name__ == "__main__":
    unittest.main()
