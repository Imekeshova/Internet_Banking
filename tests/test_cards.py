"""Card numbers, demo phone numbers and transfers by card, using only temporary databases.

Run from the project folder:   python -m unittest tests.test_cards -v
"""
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.test_bank import AMINA, ARUZHAN, KZT, invoke
import server

ARUZHAN_CARD = "4400430010421042"
DIAS_CARD = "4400430088218821"


class CardTransferChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for item in (
            patch.object(server, "DB_PATH", Path(temp.name) / "cards.sqlite3"),
            patch.object(server, "PBKDF2_ROUNDS", 1_000),
            patch.object(server, "schedule_transfer"),
            patch.object(server, "schedule_scheduled_transfer"),
        ):
            item.start()
            self.addCleanup(item.stop)
        server.init_db()
        self.cookie, self.csrf = self.login(ARUZHAN)
        self.sequence = 0

    def login(self, email):
        code, headers, data = invoke("POST", "/api/login", {"email": email, "password": "DemoPass!23"})
        self.assertEqual(code, 200)
        return headers["Set-Cookie"].split(";", 1)[0], data["csrfToken"]

    def reference(self):
        self.sequence += 1
        return f"TR-{0xCA00 + self.sequence:032X}"

    def send(self, body, path="/api/transfers"):
        payload = {"requestId": self.reference(), "fromAccountId": 1, "amount": "1500", **body}
        return invoke("POST", path, payload, cookie=self.cookie, csrf=self.csrf)

    def test_demo_customers_have_unique_phone_and_card_numbers(self):
        with server.connect() as db:
            users = db.execute("SELECT email,phone_number FROM users ORDER BY id").fetchall()
            cards = [row[0] for row in db.execute("SELECT card_number FROM accounts")]
        self.assertEqual([u["phone_number"] for u in users[:3]], ["+77011001042", "+77012008821", "+77013003307"])
        self.assertEqual(len({u["phone_number"] for u in users} - {None}), len(users))
        self.assertTrue(all(card and len(card) == 16 and card.isdigit() for card in cards))
        self.assertEqual(len(set(cards)), len(cards))

    def test_restart_keeps_existing_phone_and_card_numbers(self):
        with server.connect() as db:
            db.execute("UPDATE users SET phone_number='+77779998877' WHERE email=?", (AMINA,))
        server.init_db()
        with server.connect() as db:
            self.assertEqual(db.execute("SELECT phone_number FROM users WHERE email=?", (AMINA,)).fetchone()[0], "+77779998877")
            self.assertEqual(db.execute("SELECT card_number FROM accounts WHERE id=1").fetchone()[0], ARUZHAN_CARD)

    def test_accounts_show_own_card_and_masked_card(self):
        code, _, accounts = invoke("GET", "/api/accounts", cookie=self.cookie)
        self.assertEqual(code, 200)
        self.assertEqual(accounts[0]["card"], "4400 4300 1042 1042")
        self.assertEqual(accounts[0]["cardMasked"], "4400 •••• •••• 1042")

    def test_registration_issues_a_new_card(self):
        code, headers, _ = invoke("POST", "/api/register", {"name": "Test User", "email": "new@example.test",
                                                            "password": "CorrectHorse12", "passwordConfirmation": "CorrectHorse12"})
        self.assertEqual(code, 200)
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        _, _, accounts = invoke("GET", "/api/accounts", cookie=cookie)
        self.assertRegex(accounts[0]["card"], r"^4400 43\d\d \d{4} \d{4}$")

    def test_transfer_by_card_reaches_the_card_owner(self):
        code, _, data = self.send({"recipientCard": "4400 4300 8821 8821", "description": "Lunch"})
        self.assertEqual(code, 202, data)
        self.assertEqual((data["toAccountId"], data["to"]), (2, "Dias T."))

    def test_scheduled_transfer_by_card(self):
        due = (datetime.now(server.KZ_TIMEZONE) + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M")
        code, _, data = self.send({"recipientCard": DIAS_CARD, "scheduledFor": due, "reminderNote": "Rent"},
                                  path="/api/scheduled")
        self.assertEqual(code, 201, data)
        self.assertEqual(data["toAccountId"], 2)

    def test_unknown_and_malformed_cards_are_rejected_without_a_transfer(self):
        for card, message in (("4400 4300 0000 0000", "No account was found for this card number"),
                              ("4400 43", "Enter a valid 16-digit card number"),
                              ("4400-4300-ABCD-0000", "Enter a valid 16-digit card number")):
            code, _, data = self.send({"recipientCard": card})
            self.assertEqual((code, data["error"]), (400, message), card)
        with server.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM transfers WHERE request_id LIKE 'TR-%CA%'").fetchone()[0], 0)

    def test_sending_to_your_own_card_from_the_same_account_is_rejected(self):
        code, _, data = self.send({"recipientCard": ARUZHAN_CARD})
        self.assertEqual((code, data["error"]), (400, "Choose one of your accounts and a different recipient"))

    def test_lookup_shows_recipient_name_before_confirmation(self):
        code, _, data = invoke("GET", "/api/recipient-lookup?card=4400430088218821", cookie=self.cookie)
        self.assertEqual(code, 200)
        self.assertEqual((data["name"], data["cardMasked"], data["ownAccount"]), ("Dias T.", "4400 •••• •••• 8821", False))
        code, _, data = invoke("GET", "/api/recipient-lookup?phone=%2B7%20701%20300%2033%2007", cookie=self.cookie)
        self.assertEqual((code, data["name"]), (200, "Amina K."))
        self.assertNotIn("card", data, "A lookup must never reveal another customer's full card number")

    def test_lookup_requires_sign_in_and_reports_missing_recipients(self):
        self.assertEqual(invoke("GET", "/api/recipient-lookup?card=4400430088218821")[0], 401)
        code, _, data = invoke("GET", "/api/recipient-lookup?card=4400430000000000", cookie=self.cookie)
        self.assertEqual((code, data["error"]), (404, "No account was found for this card number"))
        code, _, data = invoke("GET", "/api/recipient-lookup?phone=%2B77011001042", cookie=self.cookie)
        self.assertEqual(code, 404, "Your own phone number is not a transfer recipient")

    def test_phone_transfer_to_demo_customer_now_works(self):
        code, _, data = self.send({"recipientPhone": "8 701 200 88 21"})
        self.assertEqual((code, data["toAccountId"]), (202, 2))
        self.assertEqual(data["amount"] * KZT, 1500 * KZT)


if __name__ == "__main__":
    unittest.main()
