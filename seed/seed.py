"""Demo data for Northstar Bank. Every person, phone and card number is fictional.

server.py calls seed_demo_data() only for an empty database, and upgrade_demo_accounts()
on every start to complete databases created by earlier versions of the demo.
This module never imports server.py: the few helpers it needs are passed as arguments.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone

DEMO_PASSWORD = "DemoPass!23"
ADMIN_EMAIL = "aruzhan@example.test"
KZT = 100  # tiyn per tenge
KZ_TIMEZONE = timezone(timedelta(hours=5))

# (user id, name, email, phone)
USERS = [
    (1, "Aruzhan S.", ADMIN_EMAIL, "+77011001042"),
    (2, "Dias T.", "dias@example.test", "+77012008821"),
    (3, "Amina K.", "amina@example.test", "+77013003307"),
    (4, "Nurlan B.", "nurlan@example.test", "+77024004415"),
    (5, "Timur A.", "timur@example.test", "+77055005526"),
    (6, "Zhanar M.", "zhanar@example.test", "+77076006637"),
    (7, "Yerlan O.", "yerlan@example.test", "+77087007748"),
    (8, "Saule N.", "saule@example.test", "+77478008859"),
    (9, "Bekzat D.", "bekzat@example.test", "+77719009960"),
    (10, "Madina R.", "madina@example.test", "+77750101071"),
    (11, "Alikhan E.", "alikhan@example.test", "+77761112182"),
    (12, "Dana Zh.", "dana@example.test", "+77772123293"),
    (13, "Ruslan I.", "ruslan@example.test", "+77783134304"),
    (14, "Kamila U.", "kamila@example.test", "+77004145415"),
]

# (account id, owner user id, masked account number, label, opening balance in KZT, card number)
# Card numbers deliberately fail the Luhn check, so none of them can be a real card.
ACCOUNTS = [
    (1, 1, "KZ•• 1042", "Everyday account", 100_000, "4400430010421042"),
    (2, 2, "KZ•• 8821", "Everyday account", 25_000, "4400430088218821"),
    (3, 3, "KZ•• 3307", "Savings account", 75_000, "4400430033073307"),
    (4, 4, "KZ•• 4415", "Everyday account", 900_000, "4400010044154415"),
    (5, 5, "KZ•• 5526", "Everyday account", 420_000, "4400000055265526"),
    (6, 6, "KZ•• 6637", "Everyday account", 310_000, "4400000066376637"),
    (7, 7, "KZ•• 7748", "Everyday account", 180_000, "4400000077487748"),
    (8, 8, "KZ•• 8859", "Everyday account", 265_000, "4400000088598859"),
    (9, 9, "KZ•• 9960", "Everyday account", 95_000, "4400000099609960"),
    (10, 10, "KZ•• 1071", "Everyday account", 540_000, "4400000010711071"),
    (11, 11, "KZ•• 2182", "Everyday account", 130_000, "4400010021822182"),
    (12, 12, "KZ•• 3293", "Everyday account", 215_000, "4400000032933293"),
    (13, 13, "KZ•• 4304", "Everyday account", 70_000, "4400000043044304"),
    (14, 14, "KZ•• 5415", "Everyday account", 160_000, "4400000054155415"),
    (15, 5, "KZ•• 5599", "Savings account", 600_000, "4400010055995599"),
    (16, 6, "KZ•• 6699", "Savings account", 350_000, "4400000066996699"),
]

# (days before now, extra hours, sender account, recipient account, KZT, description), oldest first.
# The result of each transfer follows from the balance at that moment, as in the application.
HISTORY = [
    (49, 0, 4, 1, 85_000, "Зарплата"),
    (48, 5, 1, 2, 10_000, "За обед"),
    (47, 2, 5, 6, 24_000, "Аренда"),
    (46, 7, 10, 12, 18_000, "Подарок"),
    (45, 3, 1, 3, 12_500, "Коммуналка"),
    (44, 6, 8, 14, 9_500, "Такси"),
    (42, 4, 2, 3, 12_000, "Коммуналка"),
    (41, 1, 4, 7, 45_000, "Зарплата"),
    (39, 8, 7, 9, 15_000, "Ремонт"),
    (38, 2, 1, 12, 8_000, "Продукты"),
    (36, 5, 2, 9, 11_000, "Спортзал"),
    (35, 3, 10, 11, 22_000, "Курсы"),
    (34, 6, 2, 13, 16_000, "Билеты"),  # more than the remaining balance: fails
    (32, 4, 6, 16, 30_000, "На накопительный счёт"),
    (31, 2, 1, 2, 9_000, "За обед"),
    (30, 1, 4, 1, 85_000, "Зарплата"),
    (28, 7, 14, 8, 12_000, "Подарок"),
    (27, 5, 12, 10, 14_000, "Аренда"),
    (25, 3, 1, 3, 13_200, "Коммуналка"),
    (24, 6, 5, 15, 50_000, "На накопительный счёт"),
    (22, 2, 11, 13, 7_500, "За обед"),
    (21, 4, 9, 7, 10_000, "Интернет"),
    (19, 8, 1, 8, 15_000, "Подарок"),
    (18, 5, 13, 11, 6_000, "Такси"),
    (16, 1, 8, 12, 11_500, "Продукты"),
    (15, 3, 5, 7, 250_000, "Мебель"),  # large amount to a new recipient: flagged
    (13, 6, 1, 2, 7_000, "За обед"),
    (12, 2, 10, 14, 25_000, "Курсы"),
    (10, 4, 3, 1, 6_000, "Возврат долга"),
    (9, 5, 6, 8, 19_000, "Аренда"),
    (8, 1, 4, 1, 85_000, "Зарплата"),
    (6, 7, 1, 3, 12_800, "Коммуналка"),
    (5, 3, 1, 13, 120_000, "Ноутбук"),  # large amount to a new recipient: flagged
    (4, 6, 12, 1, 5_500, "За обед"),
    (3, 2, 1, 2, 4_500, "За обед"),
    (2, 5, 7, 4, 20_000, "Возврат долга"),
    (2, 1, 9, 10, 17_000, "Спортзал"),
    (1, 2, 1, 12, 9_900, "Продукты"),
    (0, 20, 2, 1, 3_000, "Возврат долга"),
    (0, 6, 1, 8, 6_400, "Такси"),
    (0, 3, 14, 1, 8_000, "Билеты"),
]

# (days until due, local hour, sender account, recipient account, KZT, note, status, created hours ago)
SCHEDULED = [
    (3, 10, 1, 3, 12_800, "Коммуналка", "Scheduled", 30),
    (7, 9, 5, 6, 24_000, "Аренда", "Scheduled", 50),
    (12, 18, 10, 11, 22_000, "Курсы", "Scheduled", 28),
    (5, 12, 1, 2, 15_000, "Подарок", "Cancelled", 54),
]

OWNERS = {account[0]: account[1] for account in ACCOUNTS}
NAMES = {user[0]: user[1] for user in USERS}


def money(cents: int) -> str:
    return f"{cents / KZT:,.2f} KZT"


def seed_demo_data(db: sqlite3.Connection, moment: datetime, hash_password, assess_risk, add_ledger_entry) -> None:
    """Fill an empty database inside the caller's transaction."""
    seed_accounts(db, moment, hash_password, add_ledger_entry)
    seed_transfers(db, moment, assess_risk, add_ledger_entry)
    seed_scheduled(db, moment)


def seed_accounts(db: sqlite3.Connection, moment: datetime, hash_password, add_ledger_entry) -> None:
    created = (moment - timedelta(days=56)).isoformat(timespec="seconds")
    for user_id, name, email, phone in USERS:
        db.execute("INSERT INTO users(id,full_name,email,phone_number,password_hash,role,created_at) VALUES(?,?,?,?,?,?,?)",
                   (user_id, name, email, phone, hash_password(DEMO_PASSWORD),
                    "admin" if email == ADMIN_EMAIL else "customer", created))
    for account_id, user_id, number, label, opening, card in ACCOUNTS:
        db.execute("INSERT INTO customers(id,name,account_number) VALUES(?,?,?)", (account_id, NAMES[user_id], number))
        db.execute("""INSERT INTO accounts(id,customer_id,label,balance_cents,owner_user_id,card_number)
            VALUES(?,?,?,?,?,?)""", (account_id, account_id, label, opening * KZT, user_id, card))
        add_ledger_entry(db, account_id, opening * KZT, "opening", None, created)


def audit(db: sqlite3.Connection, user_id: int, action: str, entity_type: str, entity_id: str, details: str, at: str) -> None:
    db.execute("INSERT INTO audit_logs(actor_user_id,action,entity_type,entity_id,details,created_at) VALUES(?,?,?,?,?,?)",
               (user_id, action, entity_type, entity_id, details, at))


def seed_transfers(db: sqlite3.Connection, moment: datetime, assess_risk, add_ledger_entry) -> None:
    for index, (days, hours, sender, recipient, kzt, description) in enumerate(HISTORY, start=1):
        request_id, cents, user_id = f"TR-DE30{index:028d}", kzt * KZT, OWNERS[sender]
        created_at = moment - timedelta(days=days, hours=hours)
        created = created_at.isoformat(timespec="seconds")
        finished = (created_at + timedelta(seconds=3)).isoformat(timespec="seconds")
        score, reasons = assess_risk(db, user_id, recipient, cents)
        balance = db.execute("SELECT balance_cents FROM accounts WHERE id=?", (sender,)).fetchone()[0]
        completed = balance >= cents
        db.execute("""INSERT INTO transfers(request_id,sender_account_id,recipient_account_id,amount_cents,status,
            created_at,checked_at,completed_at,failure_reason,description,risk_score,risk_reason)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                   (request_id, sender, recipient, cents, "Completed" if completed else "Failed", created, finished,
                    finished if completed else None, None if completed else "Insufficient funds", description,
                    score, "; ".join(reasons)))
        audit(db, user_id, "Transfer submitted", "transfer", request_id,
              f"Submitted {money(cents)} to {NAMES[OWNERS[recipient]]}; current status is Pending.", created)
        if reasons:
            audit(db, user_id, "Transfer flagged as suspicious", "transfer", request_id,
                  f"Risk score {score}/100: " + "; ".join(reasons) + ".", created)
        if completed:
            db.execute("UPDATE accounts SET balance_cents=balance_cents-? WHERE id=?", (cents, sender))
            db.execute("UPDATE accounts SET balance_cents=balance_cents+? WHERE id=?", (cents, recipient))
            add_ledger_entry(db, sender, -cents, "transfer_out", request_id, finished)
            add_ledger_entry(db, recipient, cents, "transfer_in", request_id, finished)
            audit(db, user_id, "Transfer completed", "transfer", request_id, f"{money(cents)} transfer completed.", finished)
        else:
            audit(db, user_id, "Transfer failed", "transfer", request_id,
                  f"{money(cents)} was not sent: insufficient funds.", finished)


def seed_scheduled(db: sqlite3.Connection, moment: datetime) -> None:
    for index, (days, hour, sender, recipient, kzt, note, status, hours_ago) in enumerate(SCHEDULED, start=1):
        request_id, cents, user_id = f"TR-DE50{index:028d}", kzt * KZT, OWNERS[sender]
        local_due = (moment.astimezone(KZ_TIMEZONE) + timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)
        created_at = moment - timedelta(hours=hours_ago)
        created = created_at.isoformat(timespec="seconds")
        updated = (created_at + timedelta(hours=1)).isoformat(timespec="seconds") if status == "Cancelled" else created
        db.execute("""INSERT INTO scheduled_transfers(request_id,user_id,sender_account_id,recipient_account_id,amount_cents,
            scheduled_for,reminder_note,status,failure_reason,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,NULL,?,?)""",
                   (request_id, user_id, sender, recipient, cents, local_due.astimezone(timezone.utc).isoformat(), note,
                    status, created, updated))
        audit(db, user_id, "Scheduled transfer created", "scheduled_transfer", request_id,
              f"Scheduled {money(cents)} for {local_due:%Y-%m-%d %H:%M} UTC+5. Reminder: {note}.", created)
        if status == "Cancelled":
            audit(db, user_id, "Scheduled transfer cancelled", "scheduled_transfer", request_id,
                  f"Cancelled scheduled payment for {money(cents)}.", updated)


def upgrade_demo_accounts(db: sqlite3.Connection, timestamp: str, hash_password) -> None:
    """Complete databases created before sign-in, phone and card numbers existed.

    Only missing values are filled in; existing users, phones and cards are never replaced.
    """
    known = {user[0]: user for user in USERS[:3]}  # the only customers earlier versions created
    for customer in db.execute("SELECT id,name FROM customers").fetchall():
        customer_id = customer["id"]
        if db.execute("SELECT 1 FROM accounts WHERE customer_id=? AND owner_user_id IS NOT NULL LIMIT 1",
                      (customer_id,)).fetchone():
            continue
        _, name, email, _ = known.get(customer_id, (None, customer["name"], f"demo{customer_id}@example.test", None))
        if not db.execute("SELECT 1 FROM users WHERE email=? COLLATE NOCASE", (email,)).fetchone():
            db.execute("INSERT INTO users(full_name,email,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                       (name, email, hash_password(DEMO_PASSWORD), "customer", timestamp))
        user_id = db.execute("SELECT id FROM users WHERE email=? COLLATE NOCASE", (email,)).fetchone()[0]
        db.execute("UPDATE accounts SET owner_user_id=? WHERE customer_id=? AND owner_user_id IS NULL", (user_id, customer_id))
    db.execute("UPDATE users SET role='admin' WHERE email=? COLLATE NOCASE", (ADMIN_EMAIL,))
    cards = {account[0]: account[5] for account in ACCOUNTS}
    for account_id, (_, _, email, phone) in known.items():
        db.execute("""UPDATE users SET phone_number=? WHERE email=? COLLATE NOCASE AND phone_number IS NULL
            AND NOT EXISTS (SELECT 1 FROM users WHERE phone_number=?)""", (phone, email, phone))
        db.execute("""UPDATE accounts SET card_number=? WHERE id=? AND card_number IS NULL
            AND owner_user_id=(SELECT id FROM users WHERE email=? COLLATE NOCASE)
            AND NOT EXISTS (SELECT 1 FROM accounts WHERE card_number=?)""",
                   (cards[account_id], account_id, email, cards[account_id]))
