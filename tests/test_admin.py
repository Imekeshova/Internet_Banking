"""Administrator panel API: role checks, user list, transfer filters and summary.

Run from the repository root:   python -m unittest tests.test_admin -v
"""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from tests.test_bank import ARUZHAN, DIAS, invoke
import server

ENDPOINTS = ("/api/admin/summary", "/api/admin/users", "/api/admin/transfers")


class AdminPanelChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for item in (
            patch.object(server, "DB_PATH", Path(temp.name) / "admin.sqlite3"),
            patch.object(server, "PBKDF2_ROUNDS", 1_000),
            patch.object(server, "schedule_transfer"),
        ):
            item.start()
            self.addCleanup(item.stop)
        server.init_db()
        self.cookie, self.csrf = self.login(ARUZHAN)

    def login(self, email):
        code, headers, data = invoke("POST", "/api/login", {"email": email, "password": "DemoPass!23"})
        self.assertEqual(code, 200)
        return headers["Set-Cookie"].split(";", 1)[0], data["csrfToken"]

    def get(self, path, **query):
        code, _, data = invoke("GET", path + ("?" + urlencode(query) if query else ""), cookie=self.cookie)
        self.assertEqual(code, 200, data)
        return data

    def transfers(self, **query):
        return self.get("/api/admin/transfers", **query)

    def test_only_the_administrator_can_use_the_endpoints(self):
        dias, _ = self.login(DIAS)
        for path in ENDPOINTS + ("/api/admin/unknown",):
            with self.subTest(path=path):
                self.assertEqual(invoke("GET", path)[0], 401)
                code, _, data = invoke("GET", path, cookie=dias)
                self.assertEqual((code, data), (403, {"error": "Administrator access is required"}))
        for path in ENDPOINTS:
            self.assertEqual(invoke("GET", path, cookie=self.cookie)[0], 200)
        self.assertEqual(invoke("GET", "/api/admin/unknown", cookie=self.cookie)[0], 404)

    def test_losing_the_role_takes_effect_in_the_open_session(self):
        with server.connect() as db:
            db.execute("UPDATE users SET role='customer' WHERE email=?", (ARUZHAN,))
        self.assertEqual(invoke("GET", "/api/admin/users", cookie=self.cookie)[0], 403)

    def test_user_list_has_contacts_and_masked_cards_but_no_secrets(self):
        users = self.get("/api/admin/users")
        with server.connect() as db:
            cards = [row[0] for row in db.execute("SELECT card_number FROM accounts")]
            self.assertEqual(len(users), db.execute("SELECT COUNT(*) FROM users").fetchone()[0])
        aruzhan = users[0]
        self.assertEqual(set(aruzhan), {"id", "name", "email", "phone", "role", "createdAt", "blocked", "blockedAt",
                                        "canDelete", "accounts"})
        self.assertEqual((aruzhan["email"], aruzhan["phone"], aruzhan["role"]), (ARUZHAN, "+77011001042", "admin"))
        self.assertEqual(aruzhan["accounts"][0]["cardMasked"], "4400 •••• •••• 1042")
        self.assertEqual(len(next(u for u in users if u["name"] == "Timur A.")["accounts"]), 2)
        text = json.dumps(users)
        self.assertNotIn("pbkdf2", text)
        self.assertFalse(any(card in text or server.format_card(card) in text for card in cards))

    def test_summary_matches_the_database_and_todays_completed_transfers(self):
        before = self.get("/api/admin/summary")
        with server.connect() as db:
            self.assertEqual(before["users"], db.execute("SELECT COUNT(*) FROM users").fetchone()[0])
            self.assertEqual(before["transfers"], db.execute("SELECT COUNT(*) FROM transfers").fetchone()[0])
        self.assertEqual((before["suspicious"], before["scheduled"]), (2, 3))
        for reference, amount in (("TR-" + "A" * 32, "1500.50"), ("TR-" + "B" * 32, "900000")):
            invoke("POST", "/api/transfers", {"requestId": reference, "fromAccountId": 1, "toAccountId": 2,
                                              "amount": amount}, cookie=self.cookie, csrf=self.csrf)
            server.process_transfer(reference)  # the second one fails: insufficient funds
        after = self.get("/api/admin/summary")
        self.assertEqual(after["transfers"] - before["transfers"], 2)
        self.assertEqual(after["todayCount"] - before["todayCount"], 1)
        self.assertAlmostEqual(after["todayAmount"] - before["todayAmount"], 1500.5)
        self.assertEqual(after["suspicious"], 3)

    def test_transfers_cover_every_customer_and_filter_by_status(self):
        everything = self.transfers()
        self.assertTrue(any("Aruzhan S." not in (t["from"], t["to"]) for t in everything["transfers"]))
        created = [t["createdAt"] for t in everything["transfers"]]
        self.assertEqual(created, sorted(created, reverse=True))
        total = 0
        for status in server.ADMIN_STATUSES:
            page = self.transfers(status=status)
            self.assertTrue(all(t["status"] == status for t in page["transfers"]), status)
            total += page["total"]
        self.assertEqual(total, everything["total"])
        self.assertEqual(self.transfers(status="Scheduled")["total"], 3)
        self.assertEqual(self.transfers(status="Cancelled")["total"], 1)

    def test_search_matches_people_references_and_cyrillic_in_any_case(self):
        with server.connect() as db:
            expected = db.execute("SELECT COUNT(*) FROM transfers WHERE description='Ноутбук'").fetchone()[0]
        self.assertEqual((expected, self.transfers(q="нОУТБУК")["total"]), (1, 1))
        self.assertTrue(all("Timur A." in (t["from"], t["to"]) for t in self.transfers(q=" timur ")["transfers"]))
        reference = self.transfers()["transfers"][0]["requestId"]
        self.assertEqual([t["requestId"] for t in self.transfers(q=reference.lower())["transfers"]], [reference])
        self.assertEqual(self.transfers(q="% OR 1=1")["total"], 0)
        both = self.transfers(q="Ноутбук", status="Failed")
        self.assertEqual((both["total"], both["transfers"]), (0, []))

    def test_suspicious_filter_explains_the_score(self):
        page = self.transfers(flagged="1")
        self.assertEqual(page["total"], 2)
        for transfer in page["transfers"]:
            self.assertEqual(transfer["riskScore"], 75)
            self.assertEqual(len(transfer["riskReasons"]), 2)

    def test_pages_do_not_overlap_and_contain_everything(self):
        with patch.object(server, "ADMIN_PAGE_SIZE", 10):
            total, seen = self.transfers()["total"], []
            for offset in range(0, total, 10):
                seen += [t["requestId"] for t in self.transfers(offset=offset)["transfers"]]
        self.assertEqual((len(seen), len(set(seen))), (total, total))

    def test_executed_schedule_is_listed_once(self):
        due = "TR-DE50" + "1".zfill(28)
        with server.connect() as db:
            db.execute("UPDATE scheduled_transfers SET scheduled_for='2026-01-01T00:00:00+00:00' WHERE request_id=?", (due,))
        server.process_scheduled_transfer(due)
        self.assertEqual([t["status"] for t in self.transfers(q=due)["transfers"]], ["Completed"])

    def test_invalid_filters_are_rejected(self):
        for query in ({"status": "completed"}, {"status": "x' OR '1'='1"}, {"q": "a" * 101}, {"offset": "-1"},
                      {"offset": "1.5"}, {"offset": "9" * 30}):
            with self.subTest(query=query):
                code, _, data = invoke("GET", "/api/admin/transfers?" + urlencode(query), cookie=self.cookie)
                self.assertEqual((code, data), (400, {"error": "Invalid filter"}))


if __name__ == "__main__":
    unittest.main()
