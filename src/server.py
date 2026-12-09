from __future__ import annotations

import base64
import html
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import sqlite3
import smtplib
import ssl
import sys
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from email.message import EmailMessage
from email.utils import formataddr
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
if str(ROOT.parent) not in sys.path:
    sys.path.insert(0, str(ROOT.parent))  # makes the seed package importable from src/
from seed.seed import seed_demo_data, upgrade_demo_accounts  # noqa: E402

DB_PATH = Path(os.environ.get("BANK_DB", ROOT.parent / "banking.sqlite3"))
HOST = os.environ.get("BANK_HOST", "127.0.0.1")
PORT = int(os.environ.get("BANK_PORT", "8000"))
SESSION_SECONDS = 8 * 60 * 60
PBKDF2_ROUNDS = 310_000
CENT = 100
MIN_TRANSFER_CENTS = int(os.environ.get("BANK_MIN_TRANSFER_KZT", "100")) * CENT
MAX_TRANSFER_CENTS = int(os.environ.get("BANK_MAX_TRANSFER_KZT", "1000000")) * CENT
DAILY_LIMIT_CENTS = int(os.environ.get("BANK_DAILY_LIMIT_KZT", "2000000")) * CENT
TRANSFER_DELAY_SECONDS = int(os.environ.get("BANK_PENDING_SECONDS", "3"))
SCHEDULE_MIN_SECONDS = 30
SCHEDULE_MAX_DAYS = 365
KZ_TIMEZONE = timezone(timedelta(hours=5))
DB_LOCK = threading.Lock()
PASSWORD_RESET_TTL_SECONDS = 30 * 60
PASSWORD_RESET_RATE_LIMIT = 5
# Recipient checks show a name for a phone or card, so they are limited per user to stop guessing
# through many numbers. Kept in memory: a restart starts the count again.
LOOKUP_LIMITS = ((60, 20), (3600, 100))  # (window in seconds, checks allowed in that window)
LOOKUP_LIMITED_MESSAGE = "Too many recipient checks. Try again in a few minutes."
LOOKUP_ATTEMPTS: dict[int, list[float]] = {}
LOOKUP_LOCK = threading.Lock()
PASSWORD_RESET_RATE_KEY = os.environ.get("BANK_RESET_RATE_KEY", "").encode() or secrets.token_bytes(32)
LOGIN_FAILURE_LIMIT = 5
LOGIN_FAILURE_WINDOW_SECONDS = 15 * 60
# How many reverse proxies in front of the server append to X-Forwarded-For. 0 ignores the header,
# because a direct client could write any address in it.
TRUSTED_PROXY_HOPS = int(os.environ.get("BANK_TRUSTED_PROXY_HOPS", "0"))


def password_reset_mail_config() -> dict | None:
    host = os.environ.get("BANK_SMTP_HOST", "").strip()
    sender = os.environ.get("BANK_SMTP_FROM", "").strip()
    public_url = os.environ.get("BANK_PUBLIC_URL", "").strip().rstrip("/")
    username = os.environ.get("BANK_SMTP_USERNAME", "").strip()
    password = os.environ.get("BANK_SMTP_PASSWORD", "")
    if not host or not sender or not public_url or bool(username) != bool(password):
        return None
    try:
        port = int(os.environ.get("BANK_SMTP_PORT", "587"))
    except ValueError:
        return None
    parsed = urlparse(public_url)
    if port < 1 or port > 65535 or parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    return {"host": host, "port": port, "sender": sender, "publicUrl": public_url,
            "username": username, "password": password, "tls": "ssl" if port == 465 else "starttls"}


def send_password_reset_email(config: dict, recipient: str, display_name: str, link: str, language: str) -> None:
    messages = {
        "en": ("Reset your Northstar Bank demo password", "Hello {name},", "Use the link below to choose a new password:",
               "This link expires in 30 minutes and can only be used once.", "If you did not request this, you can ignore this email."),
        "ru": ("Сброс пароля демоверсии Northstar Bank", "Здравствуйте, {name}!", "Перейдите по ссылке ниже, чтобы задать новый пароль:",
               "Ссылка действует 30 минут и может быть использована только один раз.", "Если вы не запрашивали сброс пароля, просто проигнорируйте это письмо."),
        "kk": ("Northstar Bank демо нұсқасының құпиясөзін қалпына келтіру", "Сәлеметсіз бе, {name}!", "Жаңа құпиясөз орнату үшін төмендегі сілтемені ашыңыз:",
               "Сілтеме 30 минут жарамды және оны бір рет қана пайдалануға болады.", "Егер сұрауды сіз жібермесеңіз, бұл хатты елемеуге болады."),
    }
    subject, greeting, instruction, expiry, ignore = messages.get(language, messages["en"])
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr(("Northstar Bank", config["sender"]))
    message["To"] = recipient
    safe_greeting = greeting.format(name=display_name or "")
    message.set_content(f"{safe_greeting}\n\n{instruction}\n{link}\n\n{expiry}\n\n{ignore}\n")
    message.add_alternative(
        "<!doctype html><html><body style='font:16px/1.5 system-ui,sans-serif;color:#152923'>"
        f"<p>{html.escape(safe_greeting)}</p><p>{html.escape(instruction)}</p>"
        f"<p><a href='{html.escape(link, quote=True)}'>{html.escape(link)}</a></p>"
        f"<p>{html.escape(expiry)}</p><p>{html.escape(ignore)}</p></body></html>", subtype="html")
    context = ssl.create_default_context()
    if config["tls"] == "ssl":
        with smtplib.SMTP_SSL(config["host"], config["port"], timeout=15, context=context) as server:
            if config["username"]:
                server.login(config["username"], config["password"])
            server.send_message(message)
    else:
        with smtplib.SMTP(config["host"], config["port"], timeout=15) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            if config["username"]:
                server.login(config["username"], config["password"])
            server.send_message(message)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect():
    db = sqlite3.connect(DB_PATH, timeout=20, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    try:
        yield db
    finally:
        db.close()


def password_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ROUNDS)
    return "pbkdf2_sha256${}${}${}".format(
        PBKDF2_ROUNDS, base64.urlsafe_b64encode(salt).decode(), base64.urlsafe_b64encode(digest).decode()
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        method, rounds, salt_text, digest_text = stored.split("$", 3)
        if method != "pbkdf2_sha256":
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode())
        expected = base64.urlsafe_b64decode(digest_text.encode())
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, int(rounds))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def normalize_phone(value) -> str | None:
    """Return a canonical Kazakhstan phone (+7 followed by ten digits)."""
    if value is None or value == "":
        return None
    if not isinstance(value, str) or len(value) > 32 or not re.fullmatch(r"\+?[0-9()\s.-]+", value):
        raise ValueError("Enter a valid Kazakhstan phone number")
    digits = re.sub(r"[^0-9]", "", value)
    if len(digits) == 10:
        digits = "7" + digits
    elif len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    if len(digits) != 11 or not digits.startswith("7"):
        raise ValueError("Enter a valid Kazakhstan phone number")
    return "+" + digits


# Term deposits: annual demo rates in basis points (1500 = 15.00%) by term in months.
DEPOSIT_RATES_BPS = {3: 1300, 6: 1400, 12: 1500}
DEPOSIT_MIN_CENTS = 1_000 * CENT
YEAR_SECONDS = 365 * 24 * 60 * 60

CARD_PREFIX = "440043"  # Fictional demo range; these numbers are not real bank cards.


def normalize_card(value) -> str | None:
    """Return the 16 digits of a demo card number, accepting spaces or dashes between groups."""
    if value is None or value == "":
        return None
    if not isinstance(value, str) or len(value) > 32 or not re.fullmatch(r"[0-9\s-]+", value):
        raise ValueError("Enter a valid 16-digit card number")
    digits = re.sub(r"[^0-9]", "", value)
    if len(digits) != 16:
        raise ValueError("Enter a valid 16-digit card number")
    return digits


def format_card(digits: str | None) -> str | None:
    return " ".join(digits[i:i + 4] for i in range(0, 16, 4)) if digits else None


def mask_card(digits: str | None) -> str | None:
    """Show only the first four and last four digits, as printed on receipts."""
    return f"{digits[:4]} •••• •••• {digits[-4:]}" if digits else None


def passes_luhn(digits: str) -> bool:
    doubled = [int(d) * (1 + i % 2) for i, d in enumerate(reversed(digits))]
    return sum(d - 9 if d > 9 else d for d in doubled) % 10 == 0


def new_card_number(db: sqlite3.Connection) -> str:
    while True:
        digits = CARD_PREFIX + "".join(secrets.choice("0123456789") for _ in range(10))
        # Real cards pass the Luhn check, so a demo number must not.
        if not passes_luhn(digits) and not db.execute("SELECT 1 FROM accounts WHERE card_number=?", (digits,)).fetchone():
            return digits


def table_columns(db: sqlite3.Connection, table: str) -> set[str]:
    return {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}


def lookup_allowed(user_id: int, now: float | None = None) -> bool:
    """Count one recipient check for this user and say whether it is still within the limits."""
    now = datetime.now(timezone.utc).timestamp() if now is None else now
    longest = max(window for window, _ in LOOKUP_LIMITS)
    with LOOKUP_LOCK:
        recent = [moment for moment in LOOKUP_ATTEMPTS.get(user_id, []) if moment > now - longest]
        if any(sum(moment > now - window for moment in recent) >= allowed for window, allowed in LOOKUP_LIMITS):
            LOOKUP_ATTEMPTS[user_id] = recent
            return False
        recent.append(now)
        LOOKUP_ATTEMPTS[user_id] = recent
        return True


def init_db() -> None:
    with LOOKUP_LOCK:
        LOOKUP_ATTEMPTS.clear()
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, account_number TEXT UNIQUE NOT NULL
        );
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL COLLATE NOCASE UNIQUE,
            phone_number TEXT,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'customer' CHECK(role IN ('customer','admin')),
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL REFERENCES customers(id),
            label TEXT NOT NULL,
            balance_cents INTEGER NOT NULL CHECK(balance_cents >= 0),
            owner_user_id INTEGER REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS transfers (
            request_id TEXT PRIMARY KEY,
            sender_account_id INTEGER NOT NULL REFERENCES accounts(id),
            recipient_account_id INTEGER NOT NULL REFERENCES accounts(id),
            amount_cents INTEGER NOT NULL CHECK(amount_cents > 0),
            status TEXT NOT NULL CHECK(status IN ('Pending','Completed','Failed')),
            created_at TEXT NOT NULL,
            checked_at TEXT NOT NULL,
            completed_at TEXT,
            failure_reason TEXT,
            description TEXT NOT NULL DEFAULT '',
            scheduled_for TEXT
        );
        CREATE TABLE IF NOT EXISTS request_ids (request_id TEXT PRIMARY KEY, reserved_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS scheduled_transfers (
            request_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            sender_account_id INTEGER NOT NULL REFERENCES accounts(id),
            recipient_account_id INTEGER NOT NULL REFERENCES accounts(id),
            amount_cents INTEGER NOT NULL CHECK(amount_cents > 0),
            scheduled_for TEXT NOT NULL,
            reminder_note TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL CHECK(status IN ('Scheduled','Cancelled','Completed','Failed')),
            failure_reason TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_user_id INTEGER REFERENCES users(id),
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS app_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            csrf_token TEXT NOT NULL,
            expires_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS password_reset_tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            token_hash TEXT NOT NULL UNIQUE,
            created_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            used_at INTEGER
        );
        CREATE TABLE IF NOT EXISTS password_reset_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_key TEXT NOT NULL,
            ip_key TEXT NOT NULL,
            requested_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS login_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_key TEXT NOT NULL,
            ip_key TEXT NOT NULL,
            attempted_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS login_attempt_email ON login_attempts(email_key,attempted_at);
        CREATE INDEX IF NOT EXISTS login_attempt_ip ON login_attempts(ip_key,attempted_at);
        CREATE TABLE IF NOT EXISTS deposits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id),
            account_id INTEGER NOT NULL REFERENCES accounts(id),
            principal_cents INTEGER NOT NULL CHECK(principal_cents > 0),
            rate_bps INTEGER NOT NULL CHECK(rate_bps > 0),
            term_months INTEGER NOT NULL CHECK(term_months IN (3,6,12)),
            status TEXT NOT NULL CHECK(status IN ('Active','Closed')),
            opened_at TEXT NOT NULL,
            matures_at TEXT NOT NULL,
            closed_at TEXT,
            payout_cents INTEGER CHECK(payout_cents IS NULL OR payout_cents >= 0)
        );
        CREATE TABLE IF NOT EXISTS ledger_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL REFERENCES accounts(id),
            amount_cents INTEGER NOT NULL,
            entry_type TEXT NOT NULL CHECK(entry_type IN ('opening','transfer_in','transfer_out','deposit_open','deposit_close')),
            transfer_id TEXT REFERENCES transfers(request_id) ON DELETE SET NULL,
            created_at TEXT NOT NULL,
            CHECK(entry_type='opening' OR (entry_type IN ('transfer_in','deposit_close') AND amount_cents>0)
                  OR (entry_type IN ('transfer_out','deposit_open') AND amount_cents<0))
        );
        CREATE UNIQUE INDEX IF NOT EXISTS ledger_one_opening ON ledger_entries(account_id) WHERE entry_type='opening';
        CREATE UNIQUE INDEX IF NOT EXISTS ledger_transfer_once ON ledger_entries(transfer_id,account_id,entry_type);
        CREATE INDEX IF NOT EXISTS ledger_by_account ON ledger_entries(account_id,created_at);
        CREATE INDEX IF NOT EXISTS deposits_by_user ON deposits(user_id, opened_at DESC);
        CREATE INDEX IF NOT EXISTS transfers_sender_created ON transfers(sender_account_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS transfers_recipient_created ON transfers(recipient_account_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS sessions_expiry ON sessions(expires_at);
        CREATE INDEX IF NOT EXISTS scheduled_due ON scheduled_transfers(status,scheduled_for);
        CREATE INDEX IF NOT EXISTS audit_by_actor ON audit_logs(actor_user_id,created_at DESC);
        CREATE INDEX IF NOT EXISTS password_reset_by_user ON password_reset_tokens(user_id,expires_at);
        CREATE INDEX IF NOT EXISTS password_reset_attempt_email ON password_reset_attempts(email_key,requested_at);
        CREATE INDEX IF NOT EXISTS password_reset_attempt_ip ON password_reset_attempts(ip_key,requested_at);
        """)

        # Upgrade databases created by the earlier demo without discarding account or transfer data.
        account_columns = table_columns(db, "accounts")
        if "owner_user_id" not in account_columns:
            db.execute("ALTER TABLE accounts ADD COLUMN owner_user_id INTEGER REFERENCES users(id)")
        if "card_number" not in account_columns:
            db.execute("ALTER TABLE accounts ADD COLUMN card_number TEXT")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS accounts_card_unique ON accounts(card_number) WHERE card_number IS NOT NULL")
        transfer_columns = table_columns(db, "transfers")
        if "description" not in transfer_columns:
            db.execute("ALTER TABLE transfers ADD COLUMN description TEXT NOT NULL DEFAULT ''")
        if "scheduled_for" not in transfer_columns:
            db.execute("ALTER TABLE transfers ADD COLUMN scheduled_for TEXT")
        if "completed_at" not in transfer_columns:
            db.execute("ALTER TABLE transfers ADD COLUMN completed_at TEXT")
        if "risk_score" not in transfer_columns:
            db.execute("ALTER TABLE transfers ADD COLUMN risk_score INTEGER NOT NULL DEFAULT 0")
        if "risk_reason" not in transfer_columns:
            db.execute("ALTER TABLE transfers ADD COLUMN risk_reason TEXT NOT NULL DEFAULT ''")
        user_columns = table_columns(db, "users")
        if "phone_number" not in user_columns:
            db.execute("ALTER TABLE users ADD COLUMN phone_number TEXT")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_phone_unique ON users(phone_number) WHERE phone_number IS NOT NULL")
        if "blocked_at" not in user_columns:  # set by an administrator; NULL means the user is active
            db.execute("ALTER TABLE users ADD COLUMN blocked_at TEXT")

        # Old checked_at values were overwritten when receipts were viewed. Recover
        # completion from a success audit or a matching completed schedule instead.
        # Without either record, creation time is the documented historical fallback.
        # Only fill missing values: restarting must never move a completed transfer.
        db.execute("""UPDATE transfers SET completed_at=COALESCE(
            (SELECT a.created_at FROM audit_logs a
             WHERE a.entity_type='transfer' AND a.entity_id=transfers.request_id
               AND a.action IN ('Transfer completed','Scheduled transfer completed')
               AND julianday(a.created_at)>=julianday(transfers.created_at)
             ORDER BY julianday(a.created_at),a.id LIMIT 1),
            (SELECT s.updated_at FROM scheduled_transfers s
             WHERE s.request_id=transfers.request_id AND s.status='Completed'
               AND s.sender_account_id=transfers.sender_account_id
               AND s.recipient_account_id=transfers.recipient_account_id
               AND s.amount_cents=transfers.amount_cents
               AND s.scheduled_for=transfers.scheduled_for
               AND julianday(s.updated_at)>=julianday(transfers.created_at)),
            created_at)
            WHERE status='Completed' AND completed_at IS NULL""")
        db.execute("CREATE INDEX IF NOT EXISTS transfers_sender_completed ON transfers(sender_account_id,completed_at)")

        db.execute("BEGIN IMMEDIATE")
        try:
            sample_seeded = db.execute("SELECT 1 FROM app_meta WHERE key='sample_accounts_seeded'").fetchone()
            if not sample_seeded and db.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 0:
                seed_demo_data(db, datetime.now(timezone.utc), password_hash, assess_risk, add_ledger_entry)
            db.execute("INSERT OR IGNORE INTO app_meta(key,value) VALUES('sample_accounts_seeded','true')")
            upgrade_demo_accounts(db, now(), password_hash)
            for row in db.execute("SELECT id FROM accounts WHERE card_number IS NULL").fetchall():
                db.execute("UPDATE accounts SET card_number=? WHERE id=?", (new_card_number(db), row["id"]))
            backfill_ledger(db)
            db.commit()
        except BaseException:
            db.rollback()
            raise

        db.execute("DELETE FROM sessions WHERE expires_at <= ?", (int(datetime.now(timezone.utc).timestamp()),))


# Every balance change is also a signed ledger entry, so for each account
# SUM(amount_cents) must equal accounts.balance_cents.
RECONCILIATION_SQL = """
    SELECT a.id account_id, a.balance_cents,
        COALESCE(SUM(CASE WHEN l.entry_type='opening' THEN l.amount_cents END),0) opening_cents,
        COALESCE(SUM(CASE WHEN l.entry_type='transfer_in' THEN l.amount_cents END),0) transfer_in_cents,
        COALESCE(SUM(CASE WHEN l.entry_type='transfer_out' THEN l.amount_cents END),0) transfer_out_cents,
        COALESCE(SUM(CASE WHEN l.entry_type IN ('deposit_open','deposit_close') THEN l.amount_cents END),0) deposit_cents,
        a.balance_cents-COALESCE(SUM(l.amount_cents),0) difference_cents
    FROM accounts a LEFT JOIN ledger_entries l ON l.account_id=a.id
    GROUP BY a.id ORDER BY a.id
"""


def add_ledger_entry(db: sqlite3.Connection, account_id: int, amount_cents: int, entry_type: str,
                     transfer_id: str | None = None, created_at: str | None = None) -> None:
    """Record a signed balance change (money out is negative) in the caller's transaction."""
    db.execute("INSERT INTO ledger_entries(account_id,amount_cents,entry_type,transfer_id,created_at) VALUES(?,?,?,?,?)",
               (account_id, amount_cents, entry_type, transfer_id, created_at or now()))


def reconcile_balances(db: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return one row per account; difference_cents is zero when the ledger explains the balance."""
    return db.execute(RECONCILIATION_SQL).fetchall()


def backfill_ledger(db: sqlite3.Connection) -> None:
    """Create the ledger of accounts that existed before it, without changing any balance.

    The opening entry is the part of the balance that the stored history does not explain.
    """
    accounts = db.execute("""SELECT a.id,a.balance_cents,u.created_at FROM accounts a LEFT JOIN users u ON u.id=a.owner_user_id
        WHERE NOT EXISTS (SELECT 1 FROM ledger_entries l WHERE l.account_id=a.id AND l.entry_type='opening')""").fetchall()
    for account in accounts:
        account_id = account["id"]
        for column, entry_type, sign in (("sender_account_id", "transfer_out", -1), ("recipient_account_id", "transfer_in", 1)):
            db.execute(f"""INSERT OR IGNORE INTO ledger_entries(account_id,amount_cents,entry_type,transfer_id,created_at)
                SELECT {column},amount_cents*?,?,request_id,COALESCE(completed_at,created_at) FROM transfers
                WHERE {column}=? AND status='Completed'""", (sign, entry_type, account_id))
        if not db.execute("SELECT 1 FROM ledger_entries WHERE account_id=? AND entry_type LIKE 'deposit%'", (account_id,)).fetchone():
            db.execute("""INSERT INTO ledger_entries(account_id,amount_cents,entry_type,created_at)
                SELECT account_id,-principal_cents,'deposit_open',opened_at FROM deposits WHERE account_id=?""", (account_id,))
            db.execute("""INSERT INTO ledger_entries(account_id,amount_cents,entry_type,created_at)
                SELECT account_id,payout_cents,'deposit_close',closed_at FROM deposits
                WHERE account_id=? AND status='Closed' AND payout_cents>0""", (account_id,))
        total, first = db.execute("SELECT COALESCE(SUM(amount_cents),0),MIN(created_at) FROM ledger_entries WHERE account_id=?",
                                  (account_id,)).fetchone()
        opened = min((value for value in (account["created_at"], first) if value), default=now())
        add_ledger_entry(db, account_id, account["balance_cents"] - total, "opening", None, opened)


def create_session(db: sqlite3.Connection, user_id: int) -> tuple[str, str]:
    sid, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    expires = int(datetime.now(timezone.utc).timestamp()) + SESSION_SECONDS
    db.execute("INSERT INTO sessions(session_id,user_id,csrf_token,expires_at) VALUES(?,?,?,?)", (sid, user_id, csrf, expires))
    return sid, csrf


def insert_audit(db: sqlite3.Connection, actor_user_id: int | None, action: str,
                 entity_type: str, entity_id: str, details: str) -> None:
    db.execute("INSERT INTO audit_logs(actor_user_id,action,entity_type,entity_id,details,created_at) VALUES(?,?,?,?,?,?)",
               (actor_user_id, action, entity_type, entity_id, details, now()))


def session_cookie(value: str, max_age: int) -> str:
    """Session cookie header; Secure keeps it off plain HTTP when the public address is HTTPS."""
    secure = "; Secure" if os.environ.get("BANK_PUBLIC_URL", "").strip().lower().startswith("https://") else ""
    return f"bank_session={value}; HttpOnly; SameSite=Strict; Path=/; Max-Age={max_age}{secure}"


def login_attempt_keys(email: str, ip: str) -> tuple[str, str]:
    """Keyed hashes, so the attempts table stores neither email addresses nor IP addresses."""
    return tuple(hmac.new(PASSWORD_RESET_RATE_KEY, f"login-{kind}:{value}".encode(), hashlib.sha256).hexdigest()
                 for kind, value in (("email", email), ("ip", ip)))


def login_wait_seconds(db: sqlite3.Connection, email_key: str, ip_key: str, current_time: int) -> int:
    """Seconds until sign-in is allowed again for this email and IP address; 0 when it is allowed now."""
    since, wait = current_time - LOGIN_FAILURE_WINDOW_SECONDS, 0
    for column, key in (("email_key", email_key), ("ip_key", ip_key)):
        # The limit is lifted when the LIMIT-th newest failure leaves the window.
        row = db.execute(f"""SELECT attempted_at FROM login_attempts WHERE {column}=? AND attempted_at>?
            ORDER BY attempted_at DESC,id DESC LIMIT 1 OFFSET ?""", (key, since, LOGIN_FAILURE_LIMIT - 1)).fetchone()
        if row:
            wait = max(wait, row["attempted_at"] + LOGIN_FAILURE_WINDOW_SECONDS - current_time)
    return wait


def record_login_failure(db: sqlite3.Connection, user: sqlite3.Row | None, email_key: str, ip_key: str,
                         current_time: int) -> None:
    """Count a wrong password; the failure that reaches the limit is written to the audit log."""
    db.execute("DELETE FROM login_attempts WHERE attempted_at<=?", (current_time - LOGIN_FAILURE_WINDOW_SECONDS,))
    db.execute("INSERT INTO login_attempts(email_key,ip_key,attempted_at) VALUES(?,?,?)", (email_key, ip_key, current_time))
    if login_wait_seconds(db, email_key, ip_key, current_time):
        insert_audit(db, user["id"] if user else None, "Sign-in blocked", "user", str(user["id"]) if user else "unknown",
                     f"Sign-in was blocked for {LOGIN_FAILURE_WINDOW_SECONDS // 60} minutes after "
                     f"{LOGIN_FAILURE_LIMIT} failed attempts.")


# Suspicious-transfer detector: statistics and rules only. It flags, never blocks.
RISK_AVG_MULTIPLIER = 3
RISK_NEW_RECIPIENT_CENTS = int(os.environ.get("BANK_RISK_NEW_RECIPIENT_KZT", "100000")) * CENT
RISK_BURST_COUNT = 5
RISK_BURST_MINUTES = 10


def risk_factors(db: sqlite3.Connection, user_id: int, recipient_id: int, cents: int) -> tuple[int, list[dict]]:
    """Score a new transfer (0-100) before it is inserted; returns (score, factors).

    Each factor has a `code` and the numbers behind it, so the browser can translate it.
    """
    own = "sender_account_id IN (SELECT id FROM accounts WHERE owner_user_id=?)"
    score, factors = 0, []

    average = db.execute(f"SELECT AVG(amount_cents) FROM transfers WHERE {own} AND status<>'Failed'",
                         (user_id,)).fetchone()[0]
    if average and cents > RISK_AVG_MULTIPLIER * average:
        score += 40
        factors.append({"code": "average", "ratio": round(cents / average, 1), "average": round(average / CENT, 2)})

    known = db.execute(f"SELECT 1 FROM transfers WHERE {own} AND recipient_account_id=? LIMIT 1",
                       (user_id, recipient_id)).fetchone()
    if not known and cents >= RISK_NEW_RECIPIENT_CENTS:
        score += 35
        factors.append({"code": "newRecipient", "amount": cents / CENT})

    since = (datetime.now(timezone.utc) - timedelta(minutes=RISK_BURST_MINUTES)).isoformat(timespec="seconds")
    recent = db.execute(f"SELECT COUNT(*) FROM transfers WHERE {own} AND datetime(created_at)>=datetime(?)",
                        (user_id, since)).fetchone()[0]
    if recent >= RISK_BURST_COUNT:  # this transfer would be number recent + 1
        score += 25
        factors.append({"code": "burst", "count": RISK_BURST_COUNT, "minutes": RISK_BURST_MINUTES})

    return min(score, 100), factors


def risk_reason_text(factor: dict) -> str:
    """English reason stored in the database and shown in the audit log."""
    if factor["code"] == "average":
        return f"Amount is {factor['ratio']:.1f}x the customer's average of {factor['average']:,.2f} KZT"
    if factor["code"] == "newRecipient":
        return f"Large amount ({factor['amount']:,.2f} KZT) to a new recipient"
    return f"More than {factor['count']} transfers in {factor['minutes']} minutes"


def assess_risk(db: sqlite3.Connection, user_id: int, recipient_id: int, cents: int) -> tuple[int, list[str]]:
    """Score a new transfer (0-100) before it is inserted; returns (score, reasons)."""
    score, factors = risk_factors(db, user_id, recipient_id, cents)
    return score, [risk_reason_text(factor) for factor in factors]


def parse_scheduled_for(value: str) -> datetime:
    try:
        due = datetime.fromisoformat(value)
        if due.tzinfo is None:
            due = due.replace(tzinfo=KZ_TIMEZONE)
        return due.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Choose a valid scheduled date and time") from exc


def schedule_pending() -> None:
    with connect() as db:
        ids = [row[0] for row in db.execute("SELECT request_id FROM transfers WHERE status='Pending'")]
        scheduled = [(row[0], row[1]) for row in db.execute(
            "SELECT request_id,scheduled_for FROM scheduled_transfers WHERE status='Scheduled'")]
    for request_id in ids:
        schedule_transfer(request_id)
    for request_id, scheduled_for in scheduled:
        schedule_scheduled_transfer(request_id, scheduled_for)


def schedule_transfer(request_id: str) -> None:
    timer = threading.Timer(TRANSFER_DELAY_SECONDS, process_transfer, args=(request_id,))
    timer.daemon = True
    timer.start()


def schedule_scheduled_transfer(request_id: str, scheduled_for: str) -> None:
    try:
        delay = max((parse_scheduled_for(scheduled_for) - datetime.now(timezone.utc)).total_seconds(), 0)
    except ValueError:
        delay = 0
    timer = threading.Timer(delay, process_scheduled_transfer, args=(request_id,))
    timer.daemon = True
    timer.start()


def process_transfer(request_id: str) -> None:
    try:
        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            transfer = db.execute("SELECT * FROM transfers WHERE request_id=?", (request_id,)).fetchone()
            if not transfer or transfer["status"] != "Pending":
                db.rollback()
                return
            sender = db.execute("SELECT balance_cents,owner_user_id FROM accounts WHERE id=?", (transfer["sender_account_id"],)).fetchone()
            if not sender or sender["balance_cents"] < transfer["amount_cents"]:
                db.execute("UPDATE transfers SET status='Failed',failure_reason='Insufficient funds',checked_at=? WHERE request_id=?",
                           (now(), request_id))
                insert_audit(db, sender["owner_user_id"] if sender else None, "Transfer failed", "transfer", request_id,
                             f"{transfer['amount_cents'] / CENT:,.2f} KZT was not sent: insufficient funds.")
            else:
                db.execute("UPDATE accounts SET balance_cents=balance_cents-? WHERE id=?",
                           (transfer["amount_cents"], transfer["sender_account_id"]))
                db.execute("UPDATE accounts SET balance_cents=balance_cents+? WHERE id=?",
                           (transfer["amount_cents"], transfer["recipient_account_id"]))
                completed = now()
                db.execute("UPDATE transfers SET status='Completed',checked_at=?,completed_at=? WHERE request_id=?",
                           (completed, completed, request_id))
                add_ledger_entry(db, transfer["sender_account_id"], -transfer["amount_cents"], "transfer_out", request_id, completed)
                add_ledger_entry(db, transfer["recipient_account_id"], transfer["amount_cents"], "transfer_in", request_id, completed)
                insert_audit(db, sender["owner_user_id"], "Transfer completed", "transfer", request_id,
                             f"{transfer['amount_cents'] / CENT:,.2f} KZT transfer completed.")
            db.commit()
    except sqlite3.Error as exc:
        print(f"Could not process pending transfer {request_id}: {exc}")


def process_scheduled_transfer(request_id: str) -> None:
    try:
        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            scheduled = db.execute("SELECT * FROM scheduled_transfers WHERE request_id=?", (request_id,)).fetchone()
            if not scheduled or scheduled["status"] != "Scheduled":
                db.rollback()
                return
            due = parse_scheduled_for(scheduled["scheduled_for"])
            if due > datetime.now(timezone.utc):
                db.rollback()
                schedule_scheduled_transfer(request_id, scheduled["scheduled_for"])
                return

            sender = db.execute("SELECT balance_cents,owner_user_id FROM accounts WHERE id=?",
                                (scheduled["sender_account_id"],)).fetchone()
            recipient = db.execute("""SELECT a.id FROM accounts a LEFT JOIN users u ON u.id=a.owner_user_id
                WHERE a.id=? AND u.blocked_at IS NULL""", (scheduled["recipient_account_id"],)).fetchone()
            reason = None
            if not sender or sender["owner_user_id"] != scheduled["user_id"] or not recipient:
                reason = "Account is no longer available"
            elif scheduled["amount_cents"] < MIN_TRANSFER_CENTS:
                reason = "Amount is below the minimum transfer limit"
            elif scheduled["amount_cents"] > MAX_TRANSFER_CENTS:
                reason = "Amount exceeds the maximum per-transfer limit"
            else:
                start_utc, end_utc = local_day_bounds_utc()
                used = db.execute("""SELECT COALESCE(SUM(amount_cents),0) FROM transfers
                    WHERE sender_account_id IN (SELECT id FROM accounts WHERE owner_user_id=?)
                    AND status IN ('Pending','Completed') AND datetime(created_at)>=datetime(?) AND datetime(created_at)<datetime(?)""",
                                  (scheduled["user_id"], start_utc, end_utc)).fetchone()[0]
                if used + scheduled["amount_cents"] > DAILY_LIMIT_CENTS:
                    reason = "Daily transfer limit would be exceeded"
                elif sender["balance_cents"] < scheduled["amount_cents"]:
                    reason = "Insufficient funds at scheduled time"

            timestamp = now()
            if reason:
                db.execute("UPDATE scheduled_transfers SET status='Failed',failure_reason=?,updated_at=? WHERE request_id=?",
                           (reason, timestamp, request_id))
                insert_audit(db, scheduled["user_id"], "Scheduled transfer failed", "scheduled_transfer", request_id,
                             f"{scheduled['amount_cents'] / CENT:,.2f} KZT was not sent: {reason}.")
            else:
                # Scheduled transfers pass the same detector when the money actually moves.
                risk_score, risk_reasons = assess_risk(db, scheduled["user_id"], scheduled["recipient_account_id"],
                                                       scheduled["amount_cents"])
                try:
                    db.execute("""INSERT INTO transfers(request_id,sender_account_id,recipient_account_id,amount_cents,status,
                        created_at,checked_at,completed_at,failure_reason,description,scheduled_for,risk_score,risk_reason)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                               (request_id, scheduled["sender_account_id"], scheduled["recipient_account_id"],
                                scheduled["amount_cents"], "Completed", timestamp, timestamp, timestamp, None,
                                scheduled["reminder_note"], scheduled["scheduled_for"], risk_score, "; ".join(risk_reasons)))
                except sqlite3.IntegrityError:
                    reason = "Transfer reference is already in use"
                    db.execute("UPDATE scheduled_transfers SET status='Failed',failure_reason=?,updated_at=? WHERE request_id=?",
                               (reason, timestamp, request_id))
                    insert_audit(db, scheduled["user_id"], "Scheduled transfer failed", "scheduled_transfer", request_id,
                                 f"The transfer could not be created: {reason}.")
                else:
                    db.execute("UPDATE accounts SET balance_cents=balance_cents-? WHERE id=?",
                               (scheduled["amount_cents"], scheduled["sender_account_id"]))
                    db.execute("UPDATE accounts SET balance_cents=balance_cents+? WHERE id=?",
                               (scheduled["amount_cents"], scheduled["recipient_account_id"]))
                    add_ledger_entry(db, scheduled["sender_account_id"], -scheduled["amount_cents"], "transfer_out", request_id, timestamp)
                    add_ledger_entry(db, scheduled["recipient_account_id"], scheduled["amount_cents"], "transfer_in", request_id, timestamp)
                    db.execute("UPDATE scheduled_transfers SET status='Completed',updated_at=? WHERE request_id=?",
                               (timestamp, request_id))
                    if risk_reasons:
                        insert_audit(db, scheduled["user_id"], "Transfer flagged as suspicious", "transfer", request_id,
                                     f"Risk score {risk_score}/100: " + "; ".join(risk_reasons) + ".")
                    insert_audit(db, scheduled["user_id"], "Scheduled transfer completed", "transfer", request_id,
                                 f"{scheduled['amount_cents'] / CENT:,.2f} KZT scheduled transfer completed.")
            db.commit()
    except (sqlite3.Error, ValueError) as exc:
        print(f"Could not process scheduled transfer {request_id}: {exc}")


def account_id_from(value) -> int:
    """Reject fractional/boolean IDs instead of silently selecting another account."""
    message = "Choose one of your accounts and a different recipient"
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError(message)
    if isinstance(value, str) and not re.fullmatch(r"[0-9]+", value):
        raise ValueError(message)
    try:
        account_id = int(value)
    except ValueError as exc:
        raise ValueError(message) from exc
    if not 0 < account_id <= 2**63 - 1:
        raise ValueError(message)
    return account_id


def cents_from(value) -> int:
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or amount <= 0 or amount.as_tuple().exponent < -2:
            raise ValueError("Enter a positive amount with up to 2 decimal places")
        # Bound before multiplication/int conversion: large exponents must be a
        # validation error, not Decimal overflow or an oversized SQLite integer.
        if amount > Decimal(2**63 - 1) / CENT:
            raise ValueError("Enter a valid transfer amount")
        cents = int(amount * CENT)
    except (InvalidOperation, TypeError, ValueError) as exc:
        if isinstance(exc, ValueError) and str(exc):
            raise
        raise ValueError("Enter a valid transfer amount") from exc
    return cents


def local_day_bounds_utc() -> tuple[str, str]:
    local = datetime.now(KZ_TIMEZONE)
    start_local = local.replace(hour=0, minute=0, second=0, microsecond=0)
    end_local = start_local + timedelta(days=1)
    return (start_local.astimezone(timezone.utc).isoformat(timespec="seconds"),
            end_local.astimezone(timezone.utc).isoformat(timespec="seconds"))


def add_months(moment: datetime, months: int) -> datetime:
    """Same day N months later in UTC+5; the 31st becomes the last day of a shorter month."""
    local = moment.astimezone(KZ_TIMEZONE)
    month_index = local.month - 1 + months
    year, month = local.year + month_index // 12, month_index % 12 + 1
    next_month = datetime(year + month // 12, month % 12 + 1, 1, tzinfo=KZ_TIMEZONE)
    last_day = (next_month - timedelta(days=1)).day
    return local.replace(year=year, month=month, day=min(local.day, last_day)).astimezone(timezone.utc)


def deposit_interest_cents(principal_cents: int, rate_bps: int, start: datetime, end: datetime) -> int:
    """Simple interest for the elapsed seconds, rounded down to whole tiyn (integer arithmetic only)."""
    seconds = max(int((end - start).total_seconds()), 0)
    return principal_cents * rate_bps * seconds // (10_000 * YEAR_SECONDS)


def deposit_payload(row: sqlite3.Row, as_of: datetime) -> dict:
    opened = datetime.fromisoformat(row["opened_at"])
    matures = datetime.fromisoformat(row["matures_at"])
    full_interest = deposit_interest_cents(row["principal_cents"], row["rate_bps"], opened, matures)
    if row["status"] == "Closed":
        accrued = max((row["payout_cents"] or 0) - row["principal_cents"], 0)
    else:
        accrued = deposit_interest_cents(row["principal_cents"], row["rate_bps"], opened, min(as_of, matures))
    return {"reference": row["request_id"], "accountId": row["account_id"], "accountNumber": row["account_number"],
            "accountLabel": row["label"], "principal": row["principal_cents"] / CENT, "rate": row["rate_bps"] / 100,
            "termMonths": row["term_months"], "status": row["status"], "openedAt": row["opened_at"],
            "maturesAt": row["matures_at"], "closedAt": row["closed_at"], "accrued": accrued / CENT,
            "expectedInterest": full_interest / CENT, "matured": as_of >= matures,
            "payout": row["payout_cents"] / CENT if row["payout_cents"] is not None else None}


def deposit_rows(db: sqlite3.Connection, user_id: int, reference: str | None = None) -> list[sqlite3.Row]:
    query = """SELECT d.*,c.account_number,a.label FROM deposits d JOIN accounts a ON a.id=d.account_id
        JOIN customers c ON c.id=a.customer_id WHERE d.user_id=?"""
    params: tuple = (user_id,)
    if reference is not None:
        query += " AND d.request_id=?"
        params += (reference,)
    return db.execute(query + " ORDER BY d.status='Closed', d.opened_at DESC, d.id DESC", params).fetchall()


def analytics_periods(as_of: datetime) -> tuple[dict, dict]:
    """Current calendar week (Monday first) and month in Kazakhstan's UTC+5."""
    local = as_of.astimezone(KZ_TIMEZONE)
    midnight = local.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = midnight - timedelta(days=midnight.weekday())
    month_start = midnight.replace(day=1)
    month_end = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)

    def period(start: datetime, end: datetime) -> dict:
        return {"start": start.astimezone(timezone.utc).isoformat(timespec="seconds"),
                "end": end.astimezone(timezone.utc).isoformat(timespec="seconds"),
                "totalAmount": 0, "count": 0}

    return period(week_start, week_start + timedelta(days=7)), period(month_start, month_end)


def transfer_analytics(user_id: int) -> dict:
    as_of = now()
    week, month = analytics_periods(datetime.fromisoformat(as_of))
    # Read the full relevant ledger, independently of the 50-row activity feed.
    # Integer tiyn are summed before conversion to the API's KZT amounts.
    with connect() as db:
        rows = db.execute("""SELECT t.request_id,t.amount_cents,t.completed_at,
                ra.owner_user_id recipient_user_id,ra.customer_id recipient_customer_id,
                COALESCE(ru.full_name,rc.name) recipient_name,rc.account_number recipient_number,
                julianday(t.completed_at)>=julianday(?) in_week,
                julianday(t.completed_at)>=julianday(?) in_month
            FROM transfers t JOIN accounts sa ON sa.id=t.sender_account_id
            JOIN accounts ra ON ra.id=t.recipient_account_id
            JOIN customers rc ON rc.id=ra.customer_id
            LEFT JOIN users ru ON ru.id=ra.owner_user_id
            WHERE sa.owner_user_id=? AND t.status='Completed'
              AND julianday(t.completed_at)>=julianday(?)
              AND julianday(t.completed_at)<=julianday(?)
            ORDER BY julianday(t.completed_at),t.request_id""",
                          (week["start"], month["start"], user_id,
                           min(week["start"], month["start"]), as_of)).fetchall()
    weekly = [row for row in rows if row["in_week"]]
    monthly = [row for row in rows if row["in_month"]]
    for period, entries in ((week, weekly), (month, monthly)):
        period["totalAmount"] = sum(row["amount_cents"] for row in entries) / CENT
        period["count"] = len(entries)

    def transfer_summary(row: sqlite3.Row) -> dict:
        return {"requestId": row["request_id"], "amount": row["amount_cents"] / CENT,
                "recipient": row["recipient_name"], "recipientNumber": row["recipient_number"],
                "completedAt": row["completed_at"]}

    month["largest"] = transfer_summary(max(monthly, key=lambda row: row["amount_cents"])) if monthly else None
    month["smallest"] = transfer_summary(min(monthly, key=lambda row: row["amount_cents"])) if monthly else None
    recipients = {}
    for row in monthly:
        # Legacy accounts without an owner still represent distinct customers.
        # Negative customer IDs cannot collide with positive registered user IDs.
        recipient_id = row["recipient_user_id"] or -row["recipient_customer_id"]
        recipient = recipients.setdefault(recipient_id, {
            "recipientId": recipient_id, "name": row["recipient_name"], "count": 0, "totalCents": 0})
        recipient["count"] += 1
        recipient["totalCents"] += row["amount_cents"]
    highest_count = max((recipient["count"] for recipient in recipients.values()), default=0)
    leaders = [{"recipientId": recipient["recipientId"], "name": recipient["name"],
                "count": recipient["count"], "totalAmount": recipient["totalCents"] / CENT}
               for recipient in recipients.values() if recipient["count"] == highest_count]
    month["frequentRecipients"] = sorted(leaders, key=lambda recipient: (recipient["name"].casefold(), recipient["recipientId"]))
    return {"currency": "KZT", "timeZone": "UTC+5", "asOf": as_of, "week": week, "month": month}


# Administrator panel: read-only views of the whole bank. Handler.admin_get checks the role first.
ADMIN_STATUSES = ("Pending", "Completed", "Failed", "Scheduled", "Cancelled")
ADMIN_PAGE_SIZE = 50
ADMIN_SEARCH_LENGTH = 100


def admin_summary() -> dict:
    start_utc, end_utc = local_day_bounds_utc()
    with connect() as db:
        users = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        transfers, suspicious = db.execute("SELECT COUNT(*),COALESCE(SUM(risk_score>0),0) FROM transfers").fetchone()
        scheduled = db.execute("SELECT COUNT(*) FROM scheduled_transfers WHERE status='Scheduled'").fetchone()[0]
        blocked = db.execute("SELECT COUNT(*) FROM users WHERE blocked_at IS NOT NULL").fetchone()[0]
        today_count, today_cents = db.execute("""SELECT COUNT(*),COALESCE(SUM(amount_cents),0) FROM transfers
            WHERE status='Completed' AND datetime(completed_at)>=datetime(?) AND datetime(completed_at)<datetime(?)""",
                                              (start_utc, end_utc)).fetchone()
    return {"users": users, "blocked": blocked, "transfers": transfers, "scheduled": scheduled, "suspicious": suspicious,
            "todayCount": today_count, "todayAmount": today_cents / CENT}


def user_has_history(db: sqlite3.Connection, user_id: int) -> bool:
    """Money, transfers, schedules or deposits must stay on record, so such a user is blocked, not deleted."""
    own = "SELECT id FROM accounts WHERE owner_user_id=:user"
    return bool(db.execute(f"""SELECT
        EXISTS(SELECT 1 FROM accounts WHERE owner_user_id=:user AND balance_cents<>0)
        OR EXISTS(SELECT 1 FROM transfers WHERE sender_account_id IN ({own}) OR recipient_account_id IN ({own}))
        OR EXISTS(SELECT 1 FROM scheduled_transfers WHERE user_id=:user OR sender_account_id IN ({own})
                  OR recipient_account_id IN ({own}))
        OR EXISTS(SELECT 1 FROM deposits WHERE user_id=:user)""", {"user": user_id}).fetchone()[0])


def admin_users() -> list[dict]:
    """Every user with masked cards; password hashes and balances are never selected."""
    with connect() as db:
        users = db.execute("SELECT id,full_name,email,phone_number,role,created_at,blocked_at FROM users ORDER BY id").fetchall()
        accounts = db.execute("""SELECT a.owner_user_id,a.label,a.card_number,c.account_number FROM accounts a
            JOIN customers c ON c.id=a.customer_id WHERE a.owner_user_id IS NOT NULL ORDER BY a.id""").fetchall()
        history = {u["id"]: user_has_history(db, u["id"]) for u in users}
    return [admin_user_payload(u, [a for a in accounts if a["owner_user_id"] == u["id"]], history[u["id"]]) for u in users]


def admin_user_payload(user: sqlite3.Row, accounts: list[sqlite3.Row], has_history: bool) -> dict:
    return {"id": user["id"], "name": user["full_name"], "email": user["email"], "phone": user["phone_number"],
            "role": user["role"], "createdAt": user["created_at"], "blocked": user["blocked_at"] is not None,
            "blockedAt": user["blocked_at"], "canDelete": not has_history,
            "accounts": [{"label": a["label"], "number": a["account_number"], "cardMasked": mask_card(a["card_number"])}
                         for a in accounts]}


def admin_user(db: sqlite3.Connection, user_id: int) -> dict:
    user = db.execute("SELECT id,full_name,email,phone_number,role,created_at,blocked_at FROM users WHERE id=?",
                      (user_id,)).fetchone()
    accounts = db.execute("""SELECT a.owner_user_id,a.label,a.card_number,c.account_number FROM accounts a
        JOIN customers c ON c.id=a.customer_id WHERE a.owner_user_id=? ORDER BY a.id""", (user_id,)).fetchall()
    return admin_user_payload(user, accounts, user_has_history(db, user_id))


def admin_user_fields(payload: dict, creating: bool) -> dict:
    """Validate the fields an administrator may set; email and password are set only when creating."""
    name = str(payload.get("name", "")).strip()
    role = payload.get("role", "customer")
    if not 2 <= len(name) <= 80:
        raise ValueError("Name must be between 2 and 80 characters")
    if role not in ("customer", "admin"):
        raise ValueError("Choose a valid role")
    fields = {"name": name, "phone": normalize_phone(payload.get("phone")), "role": role}
    if creating:
        email = str(payload.get("email", "")).strip().lower()
        password = str(payload.get("password", ""))
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 254:
            raise ValueError("Enter a valid email address")
        if not 12 <= len(password) <= 128:
            raise ValueError("Password must be 12–128 characters")
        fields.update(email=email, password=password)
    return fields


def admin_transfers(status: str, search: str, flagged: bool, offset: int) -> dict:
    """One page of all transfers and scheduled instructions, newest first."""
    names = """x.request_id,x.amount_cents,x.status,x.created_at,x.failure_reason,x.scheduled_for,
        COALESCE(su.full_name,sc.name) sender_name,sc.account_number sender_number,
        COALESCE(ru.full_name,rc.name) recipient_name,rc.account_number recipient_number"""
    joins = """JOIN accounts sa ON sa.id=x.sender_account_id JOIN customers sc ON sc.id=sa.customer_id
        LEFT JOIN users su ON su.id=sa.owner_user_id
        JOIN accounts ra ON ra.id=x.recipient_account_id JOIN customers rc ON rc.id=ra.customer_id
        LEFT JOIN users ru ON ru.id=ra.owner_user_id"""
    with connect() as db:
        rows = db.execute(f"SELECT {names},x.description,x.risk_score,x.risk_reason FROM transfers x {joins}").fetchall()
        # A completed instruction already has its own row in transfers.
        rows += db.execute(f"""SELECT {names},x.reminder_note description,0 risk_score,'' risk_reason
            FROM scheduled_transfers x {joins} WHERE x.status<>'Completed'""").fetchall()
    needle = search.casefold()  # SQLite's LIKE ignores case only for ASCII, so match Cyrillic here.
    fields = ("request_id", "sender_name", "sender_number", "recipient_name", "recipient_number", "description")
    found = [row for row in rows if (not status or row["status"] == status) and (not flagged or row["risk_score"] > 0)
             and (not needle or any(needle in row[field].casefold() for field in fields))]
    found.sort(key=lambda row: (datetime.fromisoformat(row["created_at"]), row["request_id"]), reverse=True)
    return {"total": len(found), "offset": offset, "pageSize": ADMIN_PAGE_SIZE, "transfers": [
        {"requestId": row["request_id"], "from": row["sender_name"], "fromNumber": row["sender_number"],
         "to": row["recipient_name"], "toNumber": row["recipient_number"], "amount": row["amount_cents"] / CENT,
         "status": row["status"], "description": row["description"], "createdAt": row["created_at"],
         "scheduledFor": row["scheduled_for"], "failureReason": row["failure_reason"],
         "riskScore": row["risk_score"], "riskReasons": [r for r in row["risk_reason"].split("; ") if r]}
        for row in found[offset:offset + ADMIN_PAGE_SIZE]]}


ADMIN_FIND_LIMIT = 10  # results shown per group; the totals count all matches


def search_matches(query: str, texts: list, digit_fields: list) -> bool:
    """Case-insensitive text match, or digits inside a phone, card or account number (spaces and + ignored)."""
    needle = query.casefold()
    if any(needle in str(value).casefold() for value in texts if value):
        return True
    digits = re.sub(r"[^0-9]", "", query)
    variants = {digits, "7" + digits[1:] if len(digits) == 11 and digits.startswith("8") else digits}
    return len(digits) >= 4 and any(variant in re.sub(r"[^0-9]", "", str(value))
                                    for value in digit_fields if value for variant in variants)


def admin_search(query: str) -> dict:
    """One search box for users, transfers and deposits; each group returns its first matches and a total."""
    as_of = datetime.now(timezone.utc)
    with connect() as db:
        users = db.execute("SELECT id,full_name,email,phone_number,role,created_at,blocked_at FROM users ORDER BY id").fetchall()
        accounts = db.execute("""SELECT a.owner_user_id,a.label,a.card_number,c.account_number FROM accounts a
            JOIN customers c ON c.id=a.customer_id WHERE a.owner_user_id IS NOT NULL ORDER BY a.id""").fetchall()
        found_users = []
        for user in users:
            own = [a for a in accounts if a["owner_user_id"] == user["id"]]
            numbers = [a["account_number"] for a in own] + [a["card_number"] for a in own]
            if search_matches(query, [user["full_name"], user["email"], user["role"], *numbers],
                              [user["phone_number"], *numbers]):
                found_users.append((user, own))
        user_items = [admin_user_payload(user, own, user_has_history(db, user["id"]))
                      for user, own in found_users[:ADMIN_FIND_LIMIT]]
        deposits = db.execute("""SELECT d.*,c.account_number,a.label,u.full_name owner_name,u.email owner_email
            FROM deposits d JOIN accounts a ON a.id=d.account_id JOIN customers c ON c.id=a.customer_id
            JOIN users u ON u.id=d.user_id ORDER BY d.opened_at DESC,d.id DESC""").fetchall()
        found_deposits = [row for row in deposits if search_matches(
            query, [row["request_id"], row["owner_name"], row["owner_email"], row["account_number"], row["status"]],
            [row["account_number"]])]
    transfers = admin_transfers("", query, False, 0)
    return {
        "query": query, "limit": ADMIN_FIND_LIMIT,
        "users": {"total": len(found_users), "items": user_items},
        "transfers": {"total": transfers["total"], "items": transfers["transfers"][:ADMIN_FIND_LIMIT]},
        "deposits": {"total": len(found_deposits), "items": [
            {**deposit_payload(row, as_of), "owner": row["owner_name"], "ownerEmail": row["owner_email"]}
            for row in found_deposits[:ADMIN_FIND_LIMIT]]},
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "BankingDemo/2.0"

    def log_message(self, fmt: str, *args) -> None:
        # Query strings can carry reset tokens, phone numbers and card numbers: keep them out of the log.
        message = re.sub(r"\?\S*", "?[hidden]", fmt % args)
        print(f"{self.log_date_time_string()} {self.client_address[0]} {message}")

    def send_json(self, status: int, data: dict | list, extra_headers: list[tuple[str, str]] | None = None) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        for key, value in extra_headers or []:
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(raw)

    def read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= 16_384:
                raise ValueError("Request is too large")
            payload = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(payload, dict):
                raise ValueError("Invalid request")
            return payload
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError("Invalid request data") from exc

    def cookie_session(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
            sid = cookie["bank_session"].value
        except Exception:
            return None
        with connect() as db:
            row = db.execute("""SELECT s.session_id,s.user_id,s.csrf_token,u.full_name,u.email,u.phone_number,u.role
                FROM sessions s JOIN users u ON u.id=s.user_id
                WHERE s.session_id=? AND s.expires_at>? AND u.blocked_at IS NULL""",
                (sid, int(datetime.now(timezone.utc).timestamp()))).fetchone()
            return row

    def require_user(self, csrf: bool = False):
        user = self.cookie_session()
        if not user:
            self.send_json(401, {"error": "Please sign in to continue"})
            return None
        if csrf and not hmac.compare_digest(self.headers.get("X-CSRF-Token", ""), user["csrf_token"]):
            self.send_json(403, {"error": "Security token expired. Refresh the page and try again"})
            return None
        return user

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        public_files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/analytics.js": ("analytics.js", "text/javascript; charset=utf-8"),
            "/analytics.css": ("analytics.css", "text/css; charset=utf-8"),
            "/date-picker.js": ("date-picker.js", "text/javascript; charset=utf-8"),
            "/date-picker.css": ("date-picker.css", "text/css; charset=utf-8"),
            "/deposits.js": ("deposits.js", "text/javascript; charset=utf-8"),
            "/deposits.css": ("deposits.css", "text/css; charset=utf-8"),
            "/admin.js": ("admin.js", "text/javascript; charset=utf-8"),
            "/admin.css": ("admin.css", "text/css; charset=utf-8"),
        }
        if path in public_files:
            filename, content_type = public_files[path]
            body = (ROOT / filename).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "same-origin")
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/api/session":
            user = self.cookie_session()
            if not user:
                self.send_json(200, {"authenticated": False})
            else:
                self.send_json(200, {"authenticated": True, "csrfToken": user["csrf_token"],
                                     "user": {"name": user["full_name"], "email": user["email"], "phone": user["phone_number"], "role": user["role"]}})
            return
        user = self.require_user()
        if not user:
            return
        if path == "/api/profile":
            self.send_json(200, {"name": user["full_name"], "email": user["email"], "phone": user["phone_number"], "role": user["role"]})
            return
        if path.startswith("/api/admin/"):
            self.admin_get(path, user)
            return
        if path == "/api/analytics":
            self.send_json(200, transfer_analytics(user["user_id"]))
            return
        if path == "/api/accounts":
            with connect() as db:
                rows = db.execute("""SELECT a.id,a.label,a.balance_cents,a.card_number,c.account_number,u.full_name,
                    (SELECT COALESCE(SUM(principal_cents),0) FROM deposits d WHERE d.account_id=a.id AND d.status='Active') deposit_cents
                    FROM accounts a JOIN customers c ON c.id=a.customer_id
                    LEFT JOIN users u ON u.id=a.owner_user_id
                    WHERE a.owner_user_id=? ORDER BY a.id""", (user["user_id"],)).fetchall()
                self.send_json(200, [{"id": r["id"], "label": r["label"], "balance": r["balance_cents"] / CENT,
                                     "number": r["account_number"], "name": r["full_name"],
                                     "card": format_card(r["card_number"]), "cardMasked": mask_card(r["card_number"]),
                                     "onDeposits": r["deposit_cents"] / CENT}
                                    for r in rows])
            return
        if path == "/api/recipient-lookup":
            self.lookup_recipient(user)
            return
        if path == "/api/deposits":
            as_of = datetime.now(timezone.utc)
            with connect() as db:
                deposits = [deposit_payload(row, as_of) for row in deposit_rows(db, user["user_id"])]
            active = [d for d in deposits if d["status"] == "Active"]
            self.send_json(200, {"asOf": as_of.isoformat(timespec="seconds"), "minimum": DEPOSIT_MIN_CENTS / CENT,
                                 "products": [{"termMonths": months, "rate": bps / 100} for months, bps in DEPOSIT_RATES_BPS.items()],
                                 "totals": {"activePrincipal": round(sum(d["principal"] for d in active), 2),
                                            "accrued": round(sum(d["accrued"] for d in active), 2)},
                                 "deposits": deposits})
            return
        if path == "/api/recipients":
            with connect() as db:
                rows = db.execute("""SELECT a.id,c.account_number,u.full_name FROM accounts a
                    JOIN customers c ON c.id=a.customer_id JOIN users u ON u.id=a.owner_user_id
                    WHERE a.owner_user_id<>? AND u.blocked_at IS NULL ORDER BY u.full_name""",
                                  (user["user_id"],)).fetchall()
                self.send_json(200, [{"id": r["id"], "name": r["full_name"], "number": r["account_number"]} for r in rows])
            return
        if path == "/api/limits":
            start_utc, end_utc = local_day_bounds_utc()
            with connect() as db:
                used = db.execute("""SELECT COALESCE(SUM(amount_cents),0) FROM transfers
                    WHERE sender_account_id IN (SELECT id FROM accounts WHERE owner_user_id=?)
                    AND status IN ('Pending','Completed') AND datetime(created_at)>=datetime(?) AND datetime(created_at)<datetime(?)""",
                                  (user["user_id"], start_utc, end_utc)).fetchone()[0]
            self.send_json(200, {"minimum": MIN_TRANSFER_CENTS / CENT, "maximum": MAX_TRANSFER_CENTS / CENT,
                                 "daily": DAILY_LIMIT_CENTS / CENT, "usedToday": used / CENT,
                                 "remainingToday": max(DAILY_LIMIT_CENTS - used, 0) / CENT})
            return
        if path == "/api/audit-logs":
            if user["role"] != "admin":
                self.send_json(403, {"error": "Audit log access is limited to aruzhan@example.test"})
                return
            with connect() as db:
                rows = db.execute("""SELECT action,entity_type,entity_id,details,created_at FROM audit_logs
                    WHERE actor_user_id=? ORDER BY id DESC""", (user["user_id"],)).fetchall()
                self.send_json(200, [{"action": r["action"], "entityType": r["entity_type"],
                                     "reference": r["entity_id"], "details": r["details"],
                                     "createdAt": r["created_at"]} for r in rows])
            return
        if path == "/api/transfers":
            ids = self.user_account_ids(user["user_id"])
            if not ids:
                self.send_json(200, [])
                return
            placeholders = ",".join("?" for _ in ids)
            with connect() as db:
                rows = db.execute(f"""SELECT t.*,su.full_name sender_name,ru.full_name recipient_name,
                    sc.account_number sender_number,rc.account_number recipient_number
                    FROM transfers t JOIN accounts sa ON sa.id=t.sender_account_id
                    JOIN accounts ra ON ra.id=t.recipient_account_id
                    JOIN customers sc ON sc.id=sa.customer_id JOIN customers rc ON rc.id=ra.customer_id
                    LEFT JOIN users su ON su.id=sa.owner_user_id LEFT JOIN users ru ON ru.id=ra.owner_user_id
                    WHERE t.sender_account_id IN ({placeholders}) OR t.recipient_account_id IN ({placeholders})
                    ORDER BY t.created_at DESC""", (*ids, *ids)).fetchall()
                entries = [self.transfer_payload(r, ids) for r in rows]
                scheduled = db.execute("""SELECT s.*,su.full_name sender_name,ru.full_name recipient_name,
                    sc.account_number sender_number,rc.account_number recipient_number
                    FROM scheduled_transfers s JOIN accounts sa ON sa.id=s.sender_account_id
                    JOIN accounts ra ON ra.id=s.recipient_account_id
                    JOIN customers sc ON sc.id=sa.customer_id JOIN customers rc ON rc.id=ra.customer_id
                    LEFT JOIN users su ON su.id=sa.owner_user_id LEFT JOIN users ru ON ru.id=ra.owner_user_id
                    WHERE s.user_id=? AND s.status IN ('Scheduled','Cancelled','Failed')
                    ORDER BY s.created_at DESC""", (user["user_id"],)).fetchall()
                entries.extend(self.scheduled_payload(r) for r in scheduled)
                entries.sort(key=lambda row: row["createdAt"], reverse=True)
                self.send_json(200, entries)
            return
        match = re.fullmatch(r"/api/transfers/([^/]+)", path)
        if match:
            ids = self.user_account_ids(user["user_id"])
            with connect() as db:
                row = self.transfer_row(db, match.group(1))
                if row and (row["sender_account_id"] in ids or row["recipient_account_id"] in ids):
                    db.execute("UPDATE transfers SET checked_at=? WHERE request_id=? AND status='Pending'",
                               (now(), row["request_id"]))
                    row = self.transfer_row(db, row["request_id"])
                    result = self.transfer_payload(row, ids)
                else:
                    scheduled = self.scheduled_row(db, match.group(1))
                    if not scheduled or scheduled["user_id"] != user["user_id"]:
                        self.send_json(404, {"error": "Transfer not found"})
                        return
                    db.execute("UPDATE scheduled_transfers SET updated_at=? WHERE request_id=? AND status='Scheduled'",
                               (now(), scheduled["request_id"]))
                    scheduled = self.scheduled_row(db, match.group(1))
                    result = self.scheduled_payload(scheduled)
                insert_audit(db, user["user_id"], "Transfer details viewed", "transfer", result["requestId"],
                             f"Viewed transfer details; latest status is {result['status']}.")
                self.send_json(200, result)
            return
        self.send_json(404, {"error": "Not found"})

    @staticmethod
    def resolve_recipient(db: sqlite3.Connection, user_id: int, phone: str | None, card: str | None,
                          account_id: int | None) -> tuple[sqlite3.Row | None, str]:
        """Find the receiving account by phone (primary account), card number or saved account ID."""
        if phone:
            row = db.execute("""SELECT a.* FROM users u JOIN accounts a ON a.owner_user_id=u.id
                WHERE u.phone_number=? AND u.id<>? AND u.blocked_at IS NULL ORDER BY a.id LIMIT 1""", (phone, user_id)).fetchone()
            return row, "No account was found for this phone number"
        # A blocked customer cannot receive new transfers; they look like an unknown recipient.
        active = "NOT EXISTS (SELECT 1 FROM users u WHERE u.id=accounts.owner_user_id AND u.blocked_at IS NOT NULL)"
        if card:
            row = db.execute(f"SELECT * FROM accounts WHERE card_number=? AND owner_user_id IS NOT NULL AND {active}",
                             (card,)).fetchone()
            return row, "No account was found for this card number"
        row = db.execute(f"SELECT * FROM accounts WHERE id=? AND {active}", (account_id,)).fetchone()
        return row, "Choose one of your accounts and a different recipient"

    def lookup_recipient(self, user: sqlite3.Row) -> None:
        """Show who will receive the money before the customer confirms the transfer."""
        if not lookup_allowed(user["user_id"]):
            self.send_json(429, {"error": LOOKUP_LIMITED_MESSAGE})
            return
        query = parse_qs(urlparse(self.path).query)
        try:
            phone = normalize_phone(query.get("phone", [""])[0])
            card = None if phone else normalize_card(query.get("card", [""])[0])
            if not phone and not card:
                raise ValueError("Enter a phone number or choose a recipient.")
        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})
            return
        with connect() as db:
            recipient, missing = self.resolve_recipient(db, user["user_id"], phone, card, None)
            if not recipient:
                self.send_json(404, {"error": missing})
                return
            row = db.execute("""SELECT COALESCE(u.full_name,c.name) name,c.account_number,a.card_number
                FROM accounts a JOIN customers c ON c.id=a.customer_id LEFT JOIN users u ON u.id=a.owner_user_id
                WHERE a.id=?""", (recipient["id"],)).fetchone()
        self.send_json(200, {"name": row["name"], "number": row["account_number"], "cardMasked": mask_card(row["card_number"]),
                             "ownAccount": recipient["owner_user_id"] == user["user_id"]})

    def admin_get(self, path: str, user: sqlite3.Row) -> None:
        """Every administrator endpoint passes this role check; hiding the tab is not access control."""
        if user["role"] != "admin":
            self.send_json(403, {"error": "Administrator access is required"})
            return
        if path == "/api/admin/summary":
            self.send_json(200, admin_summary())
        elif path == "/api/admin/users":
            self.send_json(200, admin_users())
        elif path == "/api/admin/search":
            query = parse_qs(urlparse(self.path).query).get("q", [""])[0].strip()
            if not 2 <= len(query) <= ADMIN_SEARCH_LENGTH:
                self.send_json(400, {"error": "Enter 2 to 100 characters to search"})
                return
            self.send_json(200, admin_search(query))
        elif path == "/api/admin/transfers":
            query = parse_qs(urlparse(self.path).query)
            status = query.get("status", [""])[0]
            search = query.get("q", [""])[0].strip()
            offset = query.get("offset", ["0"])[0]
            if (status and status not in ADMIN_STATUSES) or len(search) > ADMIN_SEARCH_LENGTH \
                    or not re.fullmatch(r"[0-9]{1,9}", offset):
                self.send_json(400, {"error": "Invalid filter"})
                return
            self.send_json(200, admin_transfers(status, search, query.get("flagged", [""])[0] == "1", int(offset)))
        else:
            self.send_json(404, {"error": "Not found"})

    def admin_post(self, path: str, user: sqlite3.Row) -> None:
        """Create, edit, block, unblock or delete users. Same role check as admin_get."""
        if user["role"] != "admin":
            self.send_json(403, {"error": "Administrator access is required"})
            return
        if path == "/api/admin/users":
            self.admin_create_user(user)
            return
        match = re.fullmatch(r"/api/admin/users/([0-9]{1,9})(?:/(block|unblock|delete))?", path)
        if not match:
            self.send_json(404, {"error": "Not found"})
            return
        target_id, action = int(match.group(1)), match.group(2) or "update"
        try:
            fields = admin_user_fields(self.read_json(), creating=False) if action == "update" else None
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid details"})
            return
        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            target = db.execute("SELECT * FROM users WHERE id=?", (target_id,)).fetchone()
            if not target:
                db.rollback()
                self.send_json(404, {"error": "User not found"})
                return
            # An administrator never locks themselves out, so the bank always keeps one.
            if target_id == user["user_id"] and (action != "update" or fields["role"] != "admin"):
                db.rollback()
                self.send_json(400, {"error": "You cannot block, delete or remove the role of your own account"})
                return
            status, result = getattr(self, f"admin_{action}_user")(db, user, target, fields)
            if status >= 400:
                db.rollback()
            else:
                db.commit()
        self.send_json(status, result)

    def admin_create_user(self, admin: sqlite3.Row) -> None:
        try:
            fields = admin_user_fields(self.read_json(), creating=True)
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid details"})
            return
        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM users WHERE email=? COLLATE NOCASE", (fields["email"],)).fetchone():
                db.rollback()
                self.send_json(409, {"error": "An account with this email already exists"})
                return
            if fields["phone"] and db.execute("SELECT 1 FROM users WHERE phone_number=?", (fields["phone"],)).fetchone():
                db.rollback()
                self.send_json(409, {"error": "This phone number is already linked to another account"})
                return
            user_id = db.execute("INSERT INTO users(full_name,email,phone_number,password_hash,role,created_at) VALUES(?,?,?,?,?,?)",
                                 (fields["name"], fields["email"], fields["phone"], password_hash(fields["password"]),
                                  fields["role"], now())).lastrowid
            customer = db.execute("INSERT INTO customers(name,account_number) VALUES(?,?)",
                                  (fields["name"], "KZ•• " + secrets.token_hex(4).upper())).lastrowid
            account_id = db.execute("INSERT INTO accounts(customer_id,label,balance_cents,owner_user_id,card_number) VALUES(?,?,?,?,?)",
                                    (customer, "Everyday account", 0, user_id, new_card_number(db))).lastrowid
            add_ledger_entry(db, account_id, 0, "opening")
            insert_audit(db, admin["user_id"], "User created", "user", str(user_id),
                         f"Created {fields['name']} as {fields['role']}.")
            db.commit()
            result = admin_user(db, user_id)
        self.send_json(201, result)

    @staticmethod
    def admin_update_user(db: sqlite3.Connection, admin: sqlite3.Row, target: sqlite3.Row, fields: dict) -> tuple[int, dict]:
        if fields["phone"] and db.execute("SELECT 1 FROM users WHERE phone_number=? AND id<>?",
                                          (fields["phone"], target["id"])).fetchone():
            return 409, {"error": "This phone number is already linked to another account"}
        changes = [label for label, column, key in (("name", "full_name", "name"), ("phone number", "phone_number", "phone"),
                                                     ("role", "role", "role")) if target[column] != fields[key]]
        db.execute("UPDATE users SET full_name=?,phone_number=?,role=? WHERE id=?",
                   (fields["name"], fields["phone"], fields["role"], target["id"]))
        db.execute("UPDATE customers SET name=? WHERE id IN (SELECT customer_id FROM accounts WHERE owner_user_id=?)",
                   (fields["name"], target["id"]))
        if changes:
            insert_audit(db, admin["user_id"], "User updated", "user", str(target["id"]),
                         f"Updated {fields['name']}: " + ", ".join(changes) + ".")
        return 200, admin_user(db, target["id"])

    @staticmethod
    def admin_block_user(db: sqlite3.Connection, admin: sqlite3.Row, target: sqlite3.Row, fields: None) -> tuple[int, dict]:
        if target["blocked_at"]:
            return 409, {"error": "This user is already blocked"}
        db.execute("UPDATE users SET blocked_at=? WHERE id=?", (now(), target["id"]))
        db.execute("DELETE FROM sessions WHERE user_id=?", (target["id"],))
        db.execute("DELETE FROM password_reset_tokens WHERE user_id=?", (target["id"],))
        # Their own future payments stop too; money already moved and the history stay as they are.
        cancelled = db.execute("""UPDATE scheduled_transfers SET status='Cancelled',updated_at=?
            WHERE status='Scheduled' AND (user_id=? OR sender_account_id IN (SELECT id FROM accounts WHERE owner_user_id=?))""",
                               (now(), target["id"], target["id"])).rowcount
        insert_audit(db, admin["user_id"], "User blocked", "user", str(target["id"]),
                     f"Blocked {target['full_name']}; signed out and {cancelled} scheduled transfers cancelled.")
        return 200, admin_user(db, target["id"])

    @staticmethod
    def admin_unblock_user(db: sqlite3.Connection, admin: sqlite3.Row, target: sqlite3.Row, fields: None) -> tuple[int, dict]:
        if not target["blocked_at"]:
            return 409, {"error": "This user is not blocked"}
        db.execute("UPDATE users SET blocked_at=NULL WHERE id=?", (target["id"],))
        insert_audit(db, admin["user_id"], "User unblocked", "user", str(target["id"]), f"Unblocked {target['full_name']}.")
        return 200, admin_user(db, target["id"])

    @staticmethod
    def admin_delete_user(db: sqlite3.Connection, admin: sqlite3.Row, target: sqlite3.Row, fields: None) -> tuple[int, dict]:
        if user_has_history(db, target["id"]):
            return 409, {"error": "This user has money, transfers or deposits. Block the user instead"}
        accounts = [row["id"] for row in db.execute("SELECT id FROM accounts WHERE owner_user_id=?", (target["id"],))]
        customers = {row[0] for row in db.execute("SELECT customer_id FROM accounts WHERE owner_user_id=?", (target["id"],))}
        marks = ",".join("?" * len(accounts))
        if accounts:
            db.execute(f"DELETE FROM ledger_entries WHERE account_id IN ({marks})", accounts)
            db.execute(f"DELETE FROM accounts WHERE id IN ({marks})", accounts)
        for customer in customers:
            db.execute("DELETE FROM customers WHERE id=? AND NOT EXISTS (SELECT 1 FROM accounts WHERE customer_id=?)",
                       (customer, customer))
        db.execute("DELETE FROM audit_logs WHERE actor_user_id=?", (target["id"],))  # their sign-ins only: no money moved
        db.execute("DELETE FROM sessions WHERE user_id=?", (target["id"],))
        db.execute("DELETE FROM users WHERE id=?", (target["id"],))
        insert_audit(db, admin["user_id"], "User deleted", "user", str(target["id"]),
                     f"Deleted {target['full_name']}, who had no money, transfers or deposits.")
        return 200, {"ok": True, "id": target["id"]}

    @staticmethod
    def user_account_ids(user_id: int) -> list[int]:
        with connect() as db:
            return [r[0] for r in db.execute("SELECT id FROM accounts WHERE owner_user_id=?", (user_id,))]

    @staticmethod
    def transfer_row(db: sqlite3.Connection, request_id: str):
        return db.execute("""SELECT t.*,su.full_name sender_name,ru.full_name recipient_name,
            sc.account_number sender_number,rc.account_number recipient_number
            FROM transfers t JOIN accounts sa ON sa.id=t.sender_account_id
            JOIN accounts ra ON ra.id=t.recipient_account_id
            JOIN customers sc ON sc.id=sa.customer_id JOIN customers rc ON rc.id=ra.customer_id
            LEFT JOIN users su ON su.id=sa.owner_user_id LEFT JOIN users ru ON ru.id=ra.owner_user_id
            WHERE t.request_id=?""", (request_id,)).fetchone()

    @staticmethod
    def scheduled_row(db: sqlite3.Connection, request_id: str):
        return db.execute("""SELECT s.*,su.full_name sender_name,ru.full_name recipient_name,
            sc.account_number sender_number,rc.account_number recipient_number
            FROM scheduled_transfers s JOIN accounts sa ON sa.id=s.sender_account_id
            JOIN accounts ra ON ra.id=s.recipient_account_id
            JOIN customers sc ON sc.id=sa.customer_id JOIN customers rc ON rc.id=ra.customer_id
            LEFT JOIN users su ON su.id=sa.owner_user_id LEFT JOIN users ru ON ru.id=ra.owner_user_id
            WHERE s.request_id=?""", (request_id,)).fetchone()

    @staticmethod
    def transfer_payload(row: sqlite3.Row, account_ids: list[int]) -> dict:
        outgoing = row["sender_account_id"] in account_ids
        return {"requestId": row["request_id"], "fromAccountId": row["sender_account_id"],
                "toAccountId": row["recipient_account_id"], "from": row["sender_name"],
                "to": row["recipient_name"], "counterparty": row["recipient_name"] if outgoing else row["sender_name"],
                "recipientNumber": row["recipient_number"], "amount": row["amount_cents"] / CENT,
                "direction": "outgoing" if outgoing else "incoming", "status": row["status"],
                "description": row["description"], "createdAt": row["created_at"],
                "checkedAt": row["checked_at"], "completedAt": row["completed_at"], "failureReason": row["failure_reason"],
                "scheduledFor": row["scheduled_for"]}

    @staticmethod
    def scheduled_payload(row: sqlite3.Row) -> dict:
        return {"requestId": row["request_id"], "fromAccountId": row["sender_account_id"],
                "toAccountId": row["recipient_account_id"], "from": row["sender_name"],
                "to": row["recipient_name"], "counterparty": row["recipient_name"],
                "recipientNumber": row["recipient_number"], "amount": row["amount_cents"] / CENT,
                "direction": "outgoing", "status": row["status"], "description": row["reminder_note"],
                "createdAt": row["created_at"], "checkedAt": row["updated_at"],
                "completedAt": row["updated_at"] if row["status"] == "Completed" else None,
                "failureReason": row["failure_reason"], "scheduledFor": row["scheduled_for"]}

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/password/request-reset":
            self.request_password_reset()
            return
        if path == "/api/password/reset":
            self.reset_password_with_token()
            return
        if path == "/api/password/change":
            self.change_password()
            return
        if path in ("/api/register", "/api/login"):
            self.auth_post(path)
            return
        if path == "/api/logout":
            user = self.require_user(csrf=True)
            if not user:
                return
            with connect() as db:
                insert_audit(db, user["user_id"], "User signed out", "user", str(user["user_id"]),
                             f"{user['full_name']} signed out.")
                db.execute("DELETE FROM sessions WHERE session_id=?", (user["session_id"],))
            self.send_json(200, {"ok": True}, [("Set-Cookie", session_cookie("", 0))])
            return
        user = self.require_user(csrf=True)
        if not user:
            return
        if path.startswith("/api/admin/"):
            self.admin_post(path, user)
            return
        if path == "/api/profile":
            self.update_profile(user)
            return
        if path == "/api/account/delete":
            self.delete_account(user)
            return
        if path == "/api/next-id":
            self.send_json(200, {"requestId": "TR-" + secrets.token_hex(16).upper()})
            return
        if path == "/api/deposits":
            self.open_deposit(user)
            return
        close_match = re.fullmatch(r"/api/deposits/([^/]+)/close", path)
        if close_match:
            self.close_deposit(user, close_match.group(1))
            return
        cancel_match = re.fullmatch(r"/api/scheduled/([^/]+)/cancel", path)
        if cancel_match:
            request_id = cancel_match.group(1)
            with DB_LOCK, connect() as db:
                db.execute("BEGIN IMMEDIATE")
                scheduled = db.execute("SELECT * FROM scheduled_transfers WHERE request_id=? AND user_id=?",
                                       (request_id, user["user_id"])).fetchone()
                if not scheduled:
                    db.rollback()
                    self.send_json(404, {"error": "Scheduled transfer not found"})
                    return
                if scheduled["status"] != "Scheduled":
                    db.rollback()
                    self.send_json(409, {"error": f"This transfer is already {scheduled['status'].lower()} and cannot be cancelled"})
                    return
                timestamp = now()
                db.execute("UPDATE scheduled_transfers SET status='Cancelled',updated_at=? WHERE request_id=?",
                           (timestamp, request_id))
                insert_audit(db, user["user_id"], "Scheduled transfer cancelled", "scheduled_transfer", request_id,
                             f"Cancelled scheduled payment for {scheduled['amount_cents'] / CENT:,.2f} KZT.")
                result = self.scheduled_row(db, request_id)
                db.commit()
            self.send_json(200, self.scheduled_payload(result))
            return
        if path == "/api/scheduled":
            self.create_scheduled(user)
            return
        if path == "/api/risk-check":
            self.risk_check(user)
            return
        if path != "/api/transfers":
            self.send_json(404, {"error": "Not found"})
            return
        try:
            payload = self.read_json()
            request_id = str(payload.get("requestId", "")).strip()
            if not re.fullmatch(r"TR-[A-F0-9]{32}", request_id):
                raise ValueError("Transfer reference is invalid. Please start a new transfer")
            sender_id = account_id_from(payload.get("fromAccountId", 0))
            recipient_phone = normalize_phone(payload.get("recipientPhone"))
            recipient_card = None if recipient_phone else normalize_card(payload.get("recipientCard"))
            recipient_id = None if recipient_phone or recipient_card else account_id_from(payload.get("toAccountId", 0))
            cents = cents_from(payload.get("amount", 0))
            description = str(payload.get("description", "")).strip()
            if len(description) > 200:
                raise ValueError("Description must be 200 characters or fewer")
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid transfer"})
            return

        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            sender = db.execute("SELECT * FROM accounts WHERE id=? AND owner_user_id=?", (sender_id, user["user_id"])).fetchone()
            recipient, missing = self.resolve_recipient(db, user["user_id"], recipient_phone, recipient_card, recipient_id)
            recipient_id = recipient["id"] if recipient else None
            if not sender or not recipient or sender_id == recipient_id:
                db.rollback()
                message = missing if not recipient else "Choose one of your accounts and a different recipient"
                self.send_json(400, {"error": message})
                return

            if db.execute("SELECT 1 FROM scheduled_transfers WHERE request_id=?", (request_id,)).fetchone():
                db.rollback()
                self.send_json(409, {"error": "This reference is already attached to a scheduled transfer"})
                return

            existing = db.execute("SELECT * FROM transfers WHERE request_id=?", (request_id,)).fetchone()
            if existing:
                matches = (existing["sender_account_id"] == sender_id and existing["recipient_account_id"] == recipient_id
                           and existing["amount_cents"] == cents and existing["description"] == description)
                if not matches:
                    db.rollback()
                    self.send_json(409, {"error": "This reference is already attached to different transfer details"})
                    return
                insert_audit(db, user["user_id"], "Transfer retry received", "transfer", request_id,
                             f"Repeated request returned existing {existing['status'].lower()} transfer; no second debit was made.")
                row = self.transfer_row(db, request_id)
                db.commit()
                self.send_json(200, self.transfer_payload(row, [sender_id]))
                return

            if cents < MIN_TRANSFER_CENTS:
                insert_audit(db, user["user_id"], "Transfer rejected", "transfer", request_id,
                             f"Rejected {cents / CENT:,.2f} KZT amount below the minimum limit.")
                db.commit()
                self.send_json(400, {"error": f"Minimum transfer is {MIN_TRANSFER_CENTS / CENT:,.2f} KZT"})
                return
            if cents > MAX_TRANSFER_CENTS:
                insert_audit(db, user["user_id"], "Transfer rejected", "transfer", request_id,
                             f"Rejected {cents / CENT:,.2f} KZT amount above the maximum limit.")
                db.commit()
                self.send_json(400, {"error": f"Maximum per transfer is {MAX_TRANSFER_CENTS / CENT:,.2f} KZT"})
                return

            start_utc, end_utc = local_day_bounds_utc()
            total = db.execute("""SELECT COALESCE(SUM(amount_cents),0) FROM transfers
                WHERE sender_account_id IN (SELECT id FROM accounts WHERE owner_user_id=?)
                AND status IN ('Pending','Completed') AND datetime(created_at)>=datetime(?) AND datetime(created_at)<datetime(?)""",
                               (user["user_id"], start_utc, end_utc)).fetchone()[0]
            if total + cents > DAILY_LIMIT_CENTS:
                remaining = max(DAILY_LIMIT_CENTS - total, 0) / CENT
                insert_audit(db, user["user_id"], "Transfer rejected", "transfer", request_id,
                             f"Rejected because the daily limit would be exceeded; {remaining:,.2f} KZT remained.")
                db.commit()
                self.send_json(400, {"error": f"Daily transfer limit is {DAILY_LIMIT_CENTS / CENT:,.2f} KZT. Remaining today: {remaining:,.2f} KZT"})
                return

            risk_score, risk_reasons = assess_risk(db, user["user_id"], recipient_id, cents)
            created = now()
            db.execute("""INSERT INTO transfers(request_id,sender_account_id,recipient_account_id,amount_cents,status,
                created_at,checked_at,failure_reason,description,risk_score,risk_reason) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                       (request_id, sender_id, recipient_id, cents, "Pending", created, created, None, description,
                        risk_score, "; ".join(risk_reasons)))
            row = self.transfer_row(db, request_id)
            insert_audit(db, user["user_id"], "Transfer submitted", "transfer", request_id,
                         f"Submitted {cents / CENT:,.2f} KZT to {row['recipient_name']}; current status is Pending.")
            if risk_reasons:
                insert_audit(db, user["user_id"], "Transfer flagged as suspicious", "transfer", request_id,
                             f"Risk score {risk_score}/100: " + "; ".join(risk_reasons) + ".")
            db.commit()
        schedule_transfer(request_id)
        self.send_json(202, self.transfer_payload(row, [sender_id]))

    def risk_check(self, user: sqlite3.Row) -> None:
        """Preview the detector result for the confirmation dialog. Read-only: nothing is saved or audited."""
        if not lookup_allowed(user["user_id"]):  # it also tells whether a phone or card exists
            self.send_json(429, {"error": LOOKUP_LIMITED_MESSAGE})
            return
        try:
            payload = self.read_json()
            sender_id = account_id_from(payload.get("fromAccountId", 0))
            phone = normalize_phone(payload.get("recipientPhone"))
            card = None if phone else normalize_card(payload.get("recipientCard"))
            account_id = None if phone or card else account_id_from(payload.get("toAccountId", 0))
            cents = cents_from(payload.get("amount", 0))
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid transfer"})
            return
        with connect() as db:
            sender = db.execute("SELECT id FROM accounts WHERE id=? AND owner_user_id=?", (sender_id, user["user_id"])).fetchone()
            recipient, missing = self.resolve_recipient(db, user["user_id"], phone, card, account_id)
            if not sender or not recipient or recipient["id"] == sender_id:
                self.send_json(400, {"error": missing if not recipient else "Choose one of your accounts and a different recipient"})
                return
            score, factors = risk_factors(db, user["user_id"], recipient["id"], cents)
        self.send_json(200, {"score": score, "factors": factors, "reasons": [risk_reason_text(f) for f in factors]})

    def create_scheduled(self, user: sqlite3.Row) -> None:
        try:
            payload = self.read_json()
            request_id = str(payload.get("requestId", "")).strip()
            if not re.fullmatch(r"TR-[A-F0-9]{32}", request_id):
                raise ValueError("Transfer reference is invalid. Please start a new transfer")
            sender_id = account_id_from(payload.get("fromAccountId", 0))
            recipient_phone = normalize_phone(payload.get("recipientPhone"))
            recipient_card = None if recipient_phone else normalize_card(payload.get("recipientCard"))
            recipient_id = None if recipient_phone or recipient_card else account_id_from(payload.get("toAccountId", 0))
            cents = cents_from(payload.get("amount", 0))
            reminder = str(payload.get("reminderNote", "")).strip()
            due = parse_scheduled_for(str(payload.get("scheduledFor", "")))
            current = datetime.now(timezone.utc)
            if due < current + timedelta(seconds=SCHEDULE_MIN_SECONDS):
                raise ValueError("Choose a time at least 30 seconds in the future")
            if due > current + timedelta(days=SCHEDULE_MAX_DAYS):
                raise ValueError("Transfers can be scheduled up to 365 days ahead")
            if len(reminder) > 200:
                raise ValueError("Reminder note must be 200 characters or fewer")
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid scheduled transfer"})
            return

        if cents < MIN_TRANSFER_CENTS:
            self.send_json(400, {"error": f"Minimum transfer is {MIN_TRANSFER_CENTS / CENT:,.2f} KZT"})
            return
        if cents > MAX_TRANSFER_CENTS:
            self.send_json(400, {"error": f"Maximum per transfer is {MAX_TRANSFER_CENTS / CENT:,.2f} KZT"})
            return

        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            sender = db.execute("SELECT id FROM accounts WHERE id=? AND owner_user_id=?",
                                (sender_id, user["user_id"])).fetchone()
            recipient, missing = self.resolve_recipient(db, user["user_id"], recipient_phone, recipient_card, recipient_id)
            recipient_id = recipient["id"] if recipient else None
            used = db.execute("SELECT 1 FROM transfers WHERE request_id=? UNION SELECT 1 FROM scheduled_transfers WHERE request_id=?",
                              (request_id, request_id)).fetchone()
            if not sender or not recipient or sender_id == recipient_id:
                db.rollback()
                message = missing if not recipient else "Choose one of your accounts and a different recipient"
                self.send_json(400, {"error": message})
                return
            if used:
                db.rollback()
                self.send_json(409, {"error": "This transfer reference is already in use"})
                return
            due_text = due.isoformat()
            timestamp = now()
            db.execute("""INSERT INTO scheduled_transfers(request_id,user_id,sender_account_id,recipient_account_id,
                amount_cents,scheduled_for,reminder_note,status,failure_reason,created_at,updated_at)
                VALUES(?,?,?,?,?,?,?,'Scheduled',NULL,?,?)""",
                       (request_id, user["user_id"], sender_id, recipient_id, cents, due_text, reminder, timestamp, timestamp))
            result = self.scheduled_row(db, request_id)
            local_due = due.astimezone(KZ_TIMEZONE).strftime("%Y-%m-%d %H:%M UTC+5")
            insert_audit(db, user["user_id"], "Scheduled transfer created", "scheduled_transfer", request_id,
                         f"Scheduled {cents / CENT:,.2f} KZT for {local_due}. Reminder: {reminder or 'No reminder note'}.")
            db.commit()
        schedule_scheduled_transfer(request_id, due_text)
        self.send_json(201, self.scheduled_payload(result))

    def open_deposit(self, user: sqlite3.Row) -> None:
        """Move money from the customer's account into a term deposit, at most once per reference."""
        try:
            payload = self.read_json()
            request_id = str(payload.get("requestId", "")).strip()
            if not re.fullmatch(r"DP-[A-F0-9]{32}", request_id):
                raise ValueError("Deposit reference is invalid. Please start again")
            account_id = account_id_from(payload.get("fromAccountId", 0))
            cents = cents_from(payload.get("amount", 0))
            term = payload.get("termMonths")
            if isinstance(term, bool) or term not in DEPOSIT_RATES_BPS:
                raise ValueError("Choose a deposit term of 3, 6 or 12 months")
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid deposit"})
            return

        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT * FROM deposits WHERE request_id=?", (request_id,)).fetchone()
            if existing:
                same = (existing["user_id"] == user["user_id"] and existing["account_id"] == account_id
                        and existing["principal_cents"] == cents and existing["term_months"] == term)
                db.rollback()
                if not same:
                    self.send_json(409, {"error": "This deposit reference is already used for different details"})
                    return
                # A repeated request (for example after a lost response) returns the first result: no second debit.
                row = deposit_rows(db, user["user_id"], request_id)[0]
                self.send_json(200, deposit_payload(row, datetime.now(timezone.utc)))
                return
            account = db.execute("SELECT * FROM accounts WHERE id=? AND owner_user_id=?", (account_id, user["user_id"])).fetchone()
            if not account:
                db.rollback()
                self.send_json(400, {"error": "Account is no longer available"})
                return
            if cents < DEPOSIT_MIN_CENTS:
                db.rollback()
                self.send_json(400, {"error": "Minimum deposit is 1,000 KZT"})
                return
            if account["balance_cents"] < cents:
                db.rollback()
                self.send_json(400, {"error": "Insufficient funds"})
                return
            opened = datetime.now(timezone.utc).replace(microsecond=0)
            matures = add_months(opened, term)
            rate = DEPOSIT_RATES_BPS[term]
            db.execute("UPDATE accounts SET balance_cents=balance_cents-? WHERE id=?", (cents, account_id))
            add_ledger_entry(db, account_id, -cents, "deposit_open", None, opened.isoformat())
            db.execute("""INSERT INTO deposits(request_id,user_id,account_id,principal_cents,rate_bps,term_months,status,
                opened_at,matures_at) VALUES(?,?,?,?,?,?,'Active',?,?)""",
                       (request_id, user["user_id"], account_id, cents, rate, term,
                        opened.isoformat(), matures.isoformat()))
            insert_audit(db, user["user_id"], "Deposit opened", "deposit", request_id,
                         f"Opened a {term}-month deposit of {cents / CENT:,.2f} KZT at {rate / 100:.2f}% per year.")
            db.commit()
            row = deposit_rows(db, user["user_id"], request_id)[0]
        self.send_json(201, deposit_payload(row, opened))

    def close_deposit(self, user: sqlite3.Row, reference: str) -> None:
        """Return the deposit to its account: with full interest after maturity, without interest before it."""
        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            deposit = db.execute("SELECT * FROM deposits WHERE request_id=? AND user_id=?", (reference, user["user_id"])).fetchone()
            if not deposit:
                db.rollback()
                self.send_json(404, {"error": "Deposit not found"})
                return
            if deposit["status"] != "Active":
                db.rollback()
                self.send_json(409, {"error": "This deposit is already closed"})
                return
            closed = datetime.now(timezone.utc).replace(microsecond=0)
            matures = datetime.fromisoformat(deposit["matures_at"])
            matured = closed >= matures
            interest = deposit_interest_cents(deposit["principal_cents"], deposit["rate_bps"],
                                              datetime.fromisoformat(deposit["opened_at"]), matures) if matured else 0
            payout = deposit["principal_cents"] + interest
            db.execute("UPDATE accounts SET balance_cents=balance_cents+? WHERE id=?", (payout, deposit["account_id"]))
            add_ledger_entry(db, deposit["account_id"], payout, "deposit_close", None, closed.isoformat())
            db.execute("UPDATE deposits SET status='Closed',closed_at=?,payout_cents=? WHERE id=?",
                       (closed.isoformat(), payout, deposit["id"]))
            detail = (f"Closed deposit after maturity; {payout / CENT:,.2f} KZT including {interest / CENT:,.2f} KZT interest was returned."
                      if matured else f"Closed deposit early; {payout / CENT:,.2f} KZT was returned without interest.")
            insert_audit(db, user["user_id"], "Deposit closed", "deposit", reference, detail)
            db.commit()
            row = deposit_rows(db, user["user_id"], reference)[0]
        self.send_json(200, deposit_payload(row, closed))

    def update_profile(self, session_user: sqlite3.Row) -> None:
        try:
            payload = self.read_json()
            name = str(payload.get("name", "")).strip()
            email = str(payload.get("email", "")).strip().lower()
            phone = normalize_phone(payload.get("phone"))
            current_password = str(payload.get("currentPassword", ""))
            if not 2 <= len(name) <= 80:
                raise ValueError("Name must be between 2 and 80 characters")
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 254:
                raise ValueError("Enter a valid email address")
            if not current_password or len(current_password) > 128:
                raise ValueError("Enter your current password")
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid profile details"})
            return

        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            current = db.execute("SELECT * FROM users WHERE id=?", (session_user["user_id"],)).fetchone()
            if not current or not verify_password(current_password, current["password_hash"]):
                db.rollback()
                self.send_json(401, {"error": "Current password is incorrect"})
                return
            if db.execute("SELECT 1 FROM users WHERE email=? COLLATE NOCASE AND id<>?", (email, current["id"])).fetchone():
                db.rollback()
                self.send_json(409, {"error": "An account already uses this email address"})
                return
            if email == "aruzhan@example.test" and current["role"] != "admin":
                db.rollback()
                self.send_json(409, {"error": "This email address is reserved for the audit-log account."})
                return
            if phone and db.execute("SELECT 1 FROM users WHERE phone_number=? AND id<>?", (phone, current["id"])).fetchone():
                db.rollback()
                self.send_json(409, {"error": "This phone number is already linked to another account"})
                return
            changes = []
            if current["full_name"] != name: changes.append("name")
            if current["email"].lower() != email: changes.append("email")
            if current["phone_number"] != phone: changes.append("phone number")
            db.execute("UPDATE users SET full_name=?,email=?,phone_number=? WHERE id=?",
                       (name, email, phone, current["id"]))
            db.execute("UPDATE customers SET name=? WHERE id IN (SELECT customer_id FROM accounts WHERE owner_user_id=?)",
                       (name, current["id"]))
            if "email" in changes:  # a link sent to the previous address must stop working
                db.execute("DELETE FROM password_reset_tokens WHERE user_id=?", (current["id"],))
            if changes:
                insert_audit(db, current["id"], "Profile updated", "user", str(current["id"]),
                             "Updated personal information: " + ", ".join(changes) + ".")
            db.commit()
        self.send_json(200, {"ok": True, "user": {"name": name, "email": email, "phone": phone, "role": current["role"]}})

    def delete_account(self, session_user: sqlite3.Row) -> None:
        try:
            payload = self.read_json()
            password = str(payload.get("password", ""))
            confirmation = str(payload.get("confirmation", ""))
            if not password or len(password) > 128:
                raise ValueError("Enter your current password")
            if confirmation != "DELETE":
                raise ValueError("Type DELETE to confirm account deletion")
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid deletion request"})
            return

        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            current = db.execute("SELECT * FROM users WHERE id=?", (session_user["user_id"],)).fetchone()
            if not current or not verify_password(password, current["password_hash"]):
                db.rollback()
                self.send_json(401, {"error": "Current password is incorrect"})
                return
            accounts = db.execute("SELECT id,customer_id FROM accounts WHERE owner_user_id=?", (current["id"],)).fetchall()
            account_ids = [row["id"] for row in accounts]
            customer_ids = {row["customer_id"] for row in accounts}
            transfer_refs = []
            schedule_refs = [row[0] for row in db.execute("SELECT request_id FROM scheduled_transfers WHERE user_id=?", (current["id"],))]
            if account_ids:
                marks = ",".join("?" for _ in account_ids)
                transfer_refs = [row[0] for row in db.execute(
                    f"SELECT request_id FROM transfers WHERE sender_account_id IN ({marks}) OR recipient_account_id IN ({marks})",
                    (*account_ids, *account_ids))]
                schedule_refs = list(set(schedule_refs + [row[0] for row in db.execute(
                    f"SELECT request_id FROM scheduled_transfers WHERE sender_account_id IN ({marks}) OR recipient_account_id IN ({marks})",
                    (*account_ids, *account_ids))]))
            db.execute("DELETE FROM scheduled_transfers WHERE user_id=?", (current["id"],))
            db.execute("DELETE FROM deposits WHERE user_id=?", (current["id"],))
            if account_ids:
                marks = ",".join("?" for _ in account_ids)
                db.execute(f"DELETE FROM scheduled_transfers WHERE sender_account_id IN ({marks}) OR recipient_account_id IN ({marks})",
                           (*account_ids, *account_ids))
                db.execute(f"DELETE FROM transfers WHERE sender_account_id IN ({marks}) OR recipient_account_id IN ({marks})",
                           (*account_ids, *account_ids))
            if schedule_refs:
                marks = ",".join("?" for _ in schedule_refs)
                db.execute(f"DELETE FROM audit_logs WHERE entity_type='scheduled_transfer' AND entity_id IN ({marks})", tuple(schedule_refs))
            if transfer_refs:
                marks = ",".join("?" for _ in transfer_refs)
                db.execute(f"DELETE FROM audit_logs WHERE entity_type='transfer' AND entity_id IN ({marks})", tuple(transfer_refs))
            db.execute("DELETE FROM audit_logs WHERE actor_user_id=?", (current["id"],))
            db.execute("DELETE FROM sessions WHERE user_id=?", (current["id"],))
            if account_ids:
                marks = ",".join("?" for _ in account_ids)
                db.execute(f"DELETE FROM ledger_entries WHERE account_id IN ({marks})", tuple(account_ids))
                db.execute(f"DELETE FROM accounts WHERE id IN ({marks})", tuple(account_ids))
            for customer_id in customer_ids:
                db.execute("DELETE FROM customers WHERE id=? AND NOT EXISTS (SELECT 1 FROM accounts WHERE customer_id=?)",
                           (customer_id, customer_id))
            db.execute("DELETE FROM users WHERE id=?", (current["id"],))
            db.commit()
        self.send_json(200, {"ok": True, "message": "Account deleted"},
                       [("Set-Cookie", session_cookie("", 0))])

    def request_password_reset(self) -> None:
        config = password_reset_mail_config()
        if not config:
            self.send_json(503, {"error": "Password reset email is not configured on the server"})
            return
        try:
            payload = self.read_json()
            email = str(payload.get("email", "")).strip().lower()
            language = str(payload.get("language", "en"))
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 254:
                raise ValueError("Enter a valid email address")
            if language not in ("en", "ru", "kk"):
                language = "en"
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid request"})
            return

        current_time = int(datetime.now(timezone.utc).timestamp())
        email_key = hmac.new(PASSWORD_RESET_RATE_KEY, b"email:" + email.encode(), hashlib.sha256).hexdigest()
        remote_ip = self.client_ip()
        ip_key = hmac.new(PASSWORD_RESET_RATE_KEY, b"ip:" + remote_ip.encode(), hashlib.sha256).hexdigest()
        delivery = None
        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM password_reset_attempts WHERE requested_at<?", (current_time - 3600,))
            email_count = db.execute("SELECT COUNT(*) FROM password_reset_attempts WHERE email_key=? AND requested_at>=?",
                                     (email_key, current_time - 3600)).fetchone()[0]
            ip_count = db.execute("SELECT COUNT(*) FROM password_reset_attempts WHERE ip_key=? AND requested_at>=?",
                                  (ip_key, current_time - 3600)).fetchone()[0]
            generic = {"ok": True, "message": "If an account exists for that email, a password reset link has been sent."}
            if email_count >= PASSWORD_RESET_RATE_LIMIT or ip_count >= PASSWORD_RESET_RATE_LIMIT:
                db.commit()
                self.send_json(200, generic)
                return
            db.execute("INSERT INTO password_reset_attempts(email_key,ip_key,requested_at) VALUES(?,?,?)",
                       (email_key, ip_key, current_time))
            # A blocked user gets the same answer as everyone else, but no link.
            user = db.execute("SELECT id,full_name,email FROM users WHERE email=? COLLATE NOCASE AND blocked_at IS NULL",
                              (email,)).fetchone()
            if user:
                db.execute("DELETE FROM password_reset_tokens WHERE user_id=?", (user["id"],))
                raw_token = secrets.token_urlsafe(32)
                token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
                expires_at = current_time + PASSWORD_RESET_TTL_SECONDS
                db.execute("INSERT INTO password_reset_tokens(user_id,token_hash,created_at,expires_at) VALUES(?,?,?,?)",
                           (user["id"], token_hash, current_time, expires_at))
                link = f"{config['publicUrl']}/?reset_token={raw_token}"
                delivery = (user["email"], user["full_name"], link, language, config)
            db.commit()

        if delivery:
            threading.Thread(target=self.deliver_password_reset_email, args=delivery, daemon=True).start()
        self.send_json(200, generic)

    @staticmethod
    def deliver_password_reset_email(recipient: str, display_name: str, link: str, language: str, config: dict) -> None:
        try:
            send_password_reset_email(config, recipient, display_name, link, language)
        except (OSError, smtplib.SMTPException, ssl.SSLError) as exc:
            print(f"Could not deliver password reset email: {type(exc).__name__}")

    def reset_password_with_token(self) -> None:
        try:
            payload = self.read_json()
            token = str(payload.get("token", ""))
            new_password = str(payload.get("newPassword", ""))
            confirmation = str(payload.get("passwordConfirmation", ""))
            if not re.fullmatch(r"[A-Za-z0-9_-]{40,64}", token):
                raise ValueError("This password reset link is invalid or has expired")
            if len(new_password) < 12 or len(new_password) > 128:
                raise ValueError("New password must be 12–128 characters")
            if new_password != confirmation:
                raise ValueError("New passwords do not match")
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid reset request"})
            return

        current_time = int(datetime.now(timezone.utc).timestamp())
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            reset = db.execute("""SELECT t.id,t.user_id,u.full_name FROM password_reset_tokens t
                JOIN users u ON u.id=t.user_id
                WHERE t.token_hash=? AND t.used_at IS NULL AND t.expires_at>? AND u.blocked_at IS NULL""",
                               (token_hash, current_time)).fetchone()
            if not reset:
                db.rollback()
                self.send_json(400, {"error": "This password reset link is invalid or has expired"})
                return
            db.execute("UPDATE users SET password_hash=? WHERE id=?",
                       (password_hash(new_password), reset["user_id"]))
            db.execute("UPDATE password_reset_tokens SET used_at=? WHERE id=?", (current_time, reset["id"]))
            db.execute("DELETE FROM password_reset_tokens WHERE user_id=? AND id<>?", (reset["user_id"], reset["id"]))
            db.execute("DELETE FROM sessions WHERE user_id=?", (reset["user_id"],))
            insert_audit(db, reset["user_id"], "Password reset", "user", str(reset["user_id"]),
                         f"{reset['full_name']} reset the account password using an email link. All active sessions were signed out.")
            db.commit()
        self.send_json(200, {"ok": True})

    def change_password(self) -> None:
        try:
            payload = self.read_json()
            email = str(payload.get("email", "")).strip().lower()
            old_password = str(payload.get("oldPassword", ""))
            new_password = str(payload.get("newPassword", ""))
            confirmation = str(payload.get("passwordConfirmation", ""))
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 254:
                raise ValueError("Enter a valid email address")
            if not old_password or len(old_password) > 128:
                raise ValueError("Enter your old password")
            if len(new_password) < 12 or len(new_password) > 128:
                raise ValueError("New password must be 12–128 characters")
            if new_password != confirmation:
                raise ValueError("New passwords do not match")
            if new_password == old_password:
                raise ValueError("Choose a new password different from the old password")
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid password details"})
            return

        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            # This endpoint checks a password without a session, so it shares the sign-in limit.
            current_time = int(datetime.now(timezone.utc).timestamp())
            email_key, ip_key = login_attempt_keys(email, self.client_ip())
            wait = login_wait_seconds(db, email_key, ip_key, current_time)
            if wait:
                db.rollback()
                self.reject_blocked_login(wait)
                return
            user = db.execute("SELECT id,full_name,password_hash,blocked_at FROM users WHERE email=? COLLATE NOCASE",
                              (email,)).fetchone()
            if not user or not verify_password(old_password, user["password_hash"]):
                record_login_failure(db, user, email_key, ip_key, current_time)
                db.commit()
                self.send_json(401, {"error": "Email or old password is incorrect"})
                return
            db.execute("DELETE FROM login_attempts WHERE email_key=?", (email_key,))
            if user["blocked_at"]:
                db.commit()
                self.send_json(403, {"error": "This account is blocked. Contact the bank"})
                return
            db.execute("DELETE FROM password_reset_tokens WHERE user_id=?", (user["id"],))  # older links must stop working
            db.execute("UPDATE users SET password_hash=? WHERE id=?", (password_hash(new_password), user["id"]))
            db.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
            insert_audit(db, user["id"], "Password changed", "user", str(user["id"]),
                         f"{user['full_name']} changed the account password. All active sessions were signed out.")
            db.commit()
        self.send_json(200, {"ok": True, "message": "Password changed. Please sign in with your new password."})

    def client_ip(self) -> str:
        """The connecting address, or the one reported by the configured number of trusted proxies."""
        if TRUSTED_PROXY_HOPS > 0:
            forwarded = self.headers.get("X-Forwarded-For", "").split(",")
            if len(forwarded) >= TRUSTED_PROXY_HOPS:
                try:
                    return str(ipaddress.ip_address(forwarded[-TRUSTED_PROXY_HOPS].strip()))
                except ValueError:
                    pass
        return str(self.client_address[0])

    def reject_blocked_login(self, wait: int) -> None:
        self.send_json(429, {"error": f"Too many failed sign-in attempts. Try again in {(wait + 59) // 60} min"},
                       [("Retry-After", str(wait))])

    def auth_post(self, path: str) -> None:
        try:
            payload = self.read_json()
            email = str(payload.get("email", "")).strip().lower()
            password = str(payload.get("password", ""))
            phone = normalize_phone(payload.get("phone")) if path == "/api/register" else None
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 254:
                raise ValueError("Enter a valid email address")
            if path == "/api/register":
                name = str(payload.get("name", "")).strip()
                confirmation = str(payload.get("passwordConfirmation", ""))
                if len(name) < 2 or len(name) > 80:
                    raise ValueError("Name must be between 2 and 80 characters")
                if len(password) < 12 or len(password) > 128:
                    raise ValueError("Password must be 12–128 characters")
                if password != confirmation:
                    raise ValueError("Passwords do not match")
            elif not password or len(password) > 128:
                raise ValueError("Enter your password")
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc) or "Invalid details"})
            return

        with DB_LOCK, connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if path == "/api/register":
                if email == "aruzhan@example.test":
                    db.rollback()
                    self.send_json(409, {"error": "This email address is reserved for the audit-log account."})
                    return
                if db.execute("SELECT 1 FROM users WHERE email=? COLLATE NOCASE", (email,)).fetchone():
                    db.rollback()
                    self.send_json(409, {"error": "An account with this email already exists"})
                    return
                if phone and db.execute("SELECT 1 FROM users WHERE phone_number=?", (phone,)).fetchone():
                    db.rollback()
                    self.send_json(409, {"error": "This phone number is already linked to another account"})
                    return
                cursor = db.execute("INSERT INTO users(full_name,email,phone_number,password_hash,role,created_at) VALUES(?,?,?,?,?,?)",
                                    (name, email, phone, password_hash(password), "customer", now()))
                user_id = cursor.lastrowid
                cust = db.execute("INSERT INTO customers(name,account_number) VALUES(?,?)",
                                  (name, "KZ•• " + secrets.token_hex(4).upper())).lastrowid
                account_id = db.execute("INSERT INTO accounts(customer_id,label,balance_cents,owner_user_id,card_number) VALUES(?,?,?,?,?)",
                                        (cust, "Everyday account", 0, user_id, new_card_number(db))).lastrowid
                add_ledger_entry(db, account_id, 0, "opening")
            else:
                current_time = int(datetime.now(timezone.utc).timestamp())
                email_key, ip_key = login_attempt_keys(email, self.client_ip())
                wait = login_wait_seconds(db, email_key, ip_key, current_time)
                if wait:  # checked before the password, so a blocked guess reveals nothing
                    db.rollback()
                    self.reject_blocked_login(wait)
                    return
                found = db.execute("SELECT * FROM users WHERE email=? COLLATE NOCASE", (email,)).fetchone()
                if not found or not verify_password(password, found["password_hash"]):
                    record_login_failure(db, found, email_key, ip_key, current_time)
                    db.commit()
                    self.send_json(401, {"error": "Email or password is incorrect"})
                    return
                # Only this email's failures are forgotten: signing in to one account
                # must not reset the count of guesses made against others from the same IP.
                db.execute("DELETE FROM login_attempts WHERE email_key=?", (email_key,))
                if found["blocked_at"]:  # told only after the right password, so guessing reveals nothing
                    db.commit()
                    self.send_json(403, {"error": "This account is blocked. Contact the bank"})
                    return
                user_id = found["id"]
            db.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
            sid, csrf = create_session(db, user_id)
            user = db.execute("SELECT full_name,email,phone_number,role FROM users WHERE id=?", (user_id,)).fetchone()
            action = "Account registered" if path == "/api/register" else "User signed in"
            insert_audit(db, user_id, action, "user", str(user_id), f"{user['full_name']} {action.lower()}.")
            db.commit()
        cookie = session_cookie(sid, SESSION_SECONDS)
        self.send_json(200, {"authenticated": True, "csrfToken": csrf,
                             "user": {"name": user["full_name"], "email": user["email"], "phone": user["phone_number"], "role": user["role"]}}, [("Set-Cookie", cookie)])


if __name__ == "__main__":
    if MIN_TRANSFER_CENTS <= 0 or MAX_TRANSFER_CENTS < MIN_TRANSFER_CENTS or DAILY_LIMIT_CENTS < MAX_TRANSFER_CENTS or TRANSFER_DELAY_SECONDS < 1:
        raise SystemExit("Transfer limit settings are invalid; require 0 < minimum <= maximum <= daily limit")
    init_db()
    schedule_pending()
    print(f"Internet Banking Demo running at http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
