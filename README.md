# Internet Banking Demo

| | |
| --- | --- |
| Lecture time | Thursday 16:00–19:00 |
| Group number and name | 3, Internet Banking Demo |
| Team number | 3 |
| Project name | Internet Banking Demo |
| Live demo | https://internet-banking-bis.onrender.com |

## Team and Contribution

| Student ID | GitHub | Contribution | Main files |
| --- | --- | --- | --- |
| 24B031819 | [Imekeshova](https://github.com/Imekeshova) | **Systems analysis & requirements.** Requirements and acceptance criteria; RU / KK / EN interface; weekly and monthly statistics; localized dates and calendar; transfers by card and phone with the send-by switch; term deposits; Render deployment; aim, objectives, competitors and SWOT | `src/index.html` (client tabs, translations), `src/analytics.js`, `src/date-picker.js`, `src/deposits.js`, `src/server.py` (cards, deposits), `render.yaml`, `docs/aim_objectives.md`, `docs/competitors_swot.md`, `docs/requirements.md` |
| 24B030251 | [kozhazamshahaha](https://github.com/kozhazamshahaha) | **Data & database.** Demo data in `seed/` (14 customers with phones and cards, transfer history); ledger entries and balance reconciliation; sign-in attempt limit; admin search across users, transfers and deposits; ER diagram | `seed/seed.py`, `src/server.py` (schema, ledger, sign-in limit, admin search), `tests/test_seed.py`, `tests/test_login_limit.py`, `tests/test_admin_search.py`, `tests/test_admin_search_ui.cjs`, `docs/er_diagram.dbml` |
| 24B032037 | [SultanbekulyYelnur](https://github.com/SultanbekulyYelnur) | **Application & development.** Move to `src/`; admin panel (summary, all transfers with filters, user management: create, edit, block, unblock, delete); receipts and personal data; frontend tests for the new tabs | `src/admin.js`, `src/admin.css`, `src/server.py` (admin API), `tests/test_admin.py`, `tests/test_admin_crud.py`, `tests/test_features_ui.cjs`, `tests/helpers/app_harness.cjs` |
| 24B031756 | [Madik890](https://github.com/Madik890) | **Architecture & security.** Password reset by email; access checks on every endpoint; `Secure` session cookie on HTTPS; `.env.example`; use-case and architecture diagrams | `src/server.py` (password reset, access control), `.env.example`, `tests/test_security.py`, `docs/use_case_diagram.puml`, `docs/architecture.puml` |
| 24B032136 | [Khanshaiymm](https://github.com/Khanshaiymm) | **Testing, analytics & integration.** Core automated test suite; suspicious-transfer detector; transfer confirmation dialog with risk warning; README and final checks | `tests/test_bank.py`, `tests/test_fraud.py`, `src/server.py` (risk scoring), `src/index.html` (confirmation dialog), `README.md` |

## What the System Does

A web demo of a Kazakh internet bank. No real money is moved and all data is fictional.

- **Customers** sign in, see their accounts and masked card, send money by phone number, card number or from a saved list, schedule transfers for later, open and close term deposits, search their history, view weekly and monthly statistics and print receipts.
- **The administrator** manages users (create, edit, block, unblock, delete), searches users, transfers and deposits in one box, sees all transfers with status filters, a daily summary with suspicious transfers, and the audit log.
- **The server** checks limits, prevents double charges with a unique transfer reference, flags suspicious transfers and keeps a ledger that every balance can be reconciled with.

Main process: `enter recipient → see recipient name → check and confirm → Pending → Completed or Failed`.

## How to Run

You need **Python 3.10 or newer** (no packages to install) and, for the JavaScript tests only, **Node.js 18 or newer**. On macOS and Linux use `python3` instead of `python`.

```powershell
git clone https://github.com/Imekeshova/Internet_Banking.git
cd Internet_Banking
python src/server.py
```

Open http://127.0.0.1:8000 and sign in with a demo account:

| Role | Email | Password |
| --- | --- | --- |
| Administrator | `aruzhan@example.test` | `DemoPass!23` |
| Customer | `dias@example.test` (phone `+7 701 200 88 21`, card `4400 4300 8821 8821`) | `DemoPass!23` |

- On Windows you can also double-click `start.bat`.
- The first start creates `banking.sqlite3` and fills it from [`seed/`](seed/README.md). To start again with fresh demo data, stop the server and delete `banking.sqlite3`.
- Settings are environment variables; every one is listed with a safe example value in [`.env.example`](.env.example). No `.env` file is needed for a local run.
- Tests: `python -m unittest discover -s tests -t .` and `node --test tests/test_ui.cjs tests/test_analytics_ui.cjs tests/test_date_picker.cjs tests/test_features_ui.cjs tests/test_admin_search_ui.cjs`.

## Demo Components

| Component | Status | What is done | Where in the code |
| --- | --- | --- | --- |
| **5+ functions** | Works | Sign-in and registration, transfers by phone / card / saved recipient, scheduled transfers, term deposits, statistics, receipts, password reset, suspicious-transfer detector, transfer confirmation | [`src/server.py`](src/server.py), [`src/index.html`](src/index.html), [`src/deposits.js`](src/deposits.js), [`src/analytics.js`](src/analytics.js) |
| **Multi-language** | Works | EN / RU / KK buttons before and after sign-in; forms, statuses, errors, dates, receipts, admin and deposit tabs are translated; the choice is remembered | [`src/index.html`](src/index.html) (`I18N`), [`tests/test_ui.cjs`](tests/test_ui.cjs) |
| **Search** | Works | Customer: history search and date filters. Admin: one search box over users (name, email, phone, card, account), transfers and deposits, plus the transfer list search with status and *suspicious only* filters (Cyrillic in any case) | [`src/index.html`](src/index.html) (`historySearch`), [`src/admin.js`](src/admin.js), `/api/admin/search` and `/api/admin/transfers` in [`src/server.py`](src/server.py), [`tests/test_admin_search.py`](tests/test_admin_search.py) |
| **Admin panel** | Works | **Admin** tab only for the `admin` role: summary, user management (create, edit, block, unblock, delete), global search, all transfers; an **Audit Log** button for the administrator. The server returns `403` to everyone else | [`src/admin.js`](src/admin.js), `/api/admin/*` in [`src/server.py`](src/server.py), [`tests/test_admin.py`](tests/test_admin.py), [`tests/test_admin_crud.py`](tests/test_admin_crud.py) |

### Screenshots

| Component | Screenshot |
| --- | --- |
| Functions | [Transfer by card: recipient name in the confirmation](docs/screenshots/01_transfer_by_card_confirm.png) · [Balance and history after the transfer](docs/screenshots/02_home_after_transfer.png) · [Completed, Scheduled and Cancelled statuses](docs/screenshots/03_history_statuses.png) · [Term deposits](docs/screenshots/04_deposits.png) · [Statistics](docs/screenshots/05_statistics.png) |
| Multi-language | [EN](docs/screenshots/06_language_en.png) · [RU](docs/screenshots/07_language_ru.png) · [KK](docs/screenshots/08_language_kk.png) (signed in as a customer: there is no Admin tab) |
| Search | [Customer history search](docs/screenshots/09_search_history.png) · [Admin search over all transfers](docs/screenshots/10_search_admin.png) |
| Admin panel | [Summary](docs/screenshots/11_admin_summary.png) · [Suspicious transfers with risk reasons](docs/screenshots/12_admin_suspicious_only.png) · [Audit log](docs/screenshots/13_admin_audit_log.png) |

![Admin panel summary](docs/screenshots/11_admin_summary.png)

## Documents

| Document | File |
| --- | --- |
| Aim and objectives | [`docs/aim_objectives.md`](docs/aim_objectives.md) |
| Competitors and SWOT | [`docs/competitors_swot.md`](docs/competitors_swot.md) |
| Requirements linked to tests | [`docs/requirements.md`](docs/requirements.md) |
| Use-case diagram | [`docs/use_case_diagram.png`](docs/use_case_diagram.png) ([source](docs/use_case_diagram.puml)) |
| ER diagram | [`docs/er_diagram.png`](docs/er_diagram.png) ([source](docs/er_diagram.dbml)) |
| Architecture | [`docs/architecture.png`](docs/architecture.png) ([source](docs/architecture.puml)) |
| Branch terminal cost (TCO) | [`docs/terminal_tco.md`](docs/terminal_tco.md) |
| Screenshots | [`docs/screenshots/`](docs/screenshots/) |
| AI use | [`AI_USAGE.md`](AI_USAGE.md) |

## Live Demo

**https://internet-banking-bis.onrender.com** — sign in with `aruzhan@example.test` / `DemoPass!23` (administrator) or any demo customer below.

Free Render plan: after about 15 minutes without visits the service sleeps, and the first visit takes about 50 seconds. The disk is temporary, so after a restart or a new deploy the database is created again from `seed/`. Password-reset email is not configured there.

## Project Structure

```text
Internet_Banking/
├── docs/
│   ├── aim_objectives.md     # Project aim and objectives
│   ├── terminal_tco.md       # 5-year cost of one branch terminal
│   ├── competitors_swot.md   # Competitor analysis and SWOT
│   ├── requirements.md       # Requirements traceability table linked to tests
│   ├── er_diagram.dbml/.png  # Database ER diagram
│   ├── use_case_diagram.puml/.png # Use case diagram (PlantUML)
│   └── architecture.puml/.png     # Architecture diagram (PlantUML)
├── seed/
│   ├── seed.py           # Demo users, accounts, cards and transfer history
│   └── README.md         # What the demo data contains
├── src/
│   ├── server.py         # Python HTTP server, SQLite database & background worker
│   ├── index.html        # Single-page web client interface
│   ├── analytics.js/.css # Statistics tab
│   ├── date-picker.js/.css # Localized date entry and keyboard-accessible calendar
│   ├── deposits.js/.css  # Term deposits tab
│   └── admin.js/.css     # Administrator panel
├── tests/
│   ├── __init__.py       # Test package; adds src/ to the import path
│   ├── helpers/app_harness.cjs # Shared DOM adapter for the JavaScript tests
│   ├── test_bank.py      # Core, security, audit & reconciliation tests
│   ├── test_analytics.py # Period boundaries, aggregation, privacy & migration
│   ├── test_limits.py    # Invalid inputs and UTC+5 daily-limit boundaries
│   ├── test_scheduled.py # Scheduled transfer lifecycle and recovery
│   ├── test_fraud.py     # Suspicious-transfer detector rules and audit flags
│   ├── test_cards.py     # Card and phone numbers, transfers by card
│   ├── test_deposits.py  # Opening, interest and closing of term deposits
│   ├── test_admin.py     # Administrator panel API
│   ├── test_admin_crud.py # Creating, editing, blocking and deleting users
│   ├── test_admin_search.py # Admin search across users, transfers and deposits
│   ├── test_security.py  # Access control, sessions, cookies and configuration
│   ├── test_login_limit.py # Sign-in attempt limit
│   ├── test_recipient_lookup_limit.py # Limit on recipient checks by phone or card
│   ├── test_seed.py      # Demo data and ledger reconciliation
│   ├── test_ui.cjs       # Localization and form behavior checks
│   ├── test_analytics_ui.cjs # Async statistics and keyboard-focus regressions
│   ├── test_date_picker.cjs # Date parsing, leap years and timezone independence
│   ├── test_features_ui.cjs # Admin, deposits and phone/card transfer screens
│   └── test_admin_search_ui.cjs # Admin search box
├── .env.example          # All settings with safe example values
├── render.yaml           # Render deployment config
├── start.bat             # One-click Windows launcher
└── README.md             # Project documentation
```

## Run on Windows

1. Install **Python 3.10** or newer.
2. Open PowerShell in the repository root and run:

```powershell
python src/server.py
```

3. Open `http://127.0.0.1:8000` in your browser.
4. Stop the server with `Ctrl+C`.

You can also double-click `start.bat`. The app creates or upgrades `banking.sqlite3` in the repository root at startup and preserves existing demo balances and transfer history. To reset the entire demo, stop the server and remove `banking.sqlite3`. Set `BANK_PORT` to choose another local port or `BANK_DB` to use a different database path.

## Demo Sign-Ins

A new database is filled from [`seed/`](seed/README.md) with **14 demo customers and 16 accounts**. Every demo customer uses the same password: **`DemoPass!23`**. The accounts most often used in the demo:

| Customer | Email | Role | Opening Balance |
| --- | --- | --- | --- |
| **Aruzhan S.** | `aruzhan@example.test` | Administrator | ₸100,000.00 |
| **Dias T.** | `dias@example.test` | Customer | ₸25,000.00 |
| **Amina K.** | `amina@example.test` | Customer | ₸75,000.00 |

The full list with phone and card numbers is in [`seed/README.md`](seed/README.md). All people, phones and cards are fictional, and every card number fails the Luhn check.

The seed also adds about seven weeks of history counted back from the first start: **41 transfers** (40 completed and one failed for insufficient funds, two of them flagged as suspicious) and **4 scheduled transfers** (3 waiting and 1 cancelled). Because of this, the opening balances above change right away, and the Statistics tab already has data for the current week and month. Restarting the server never adds the demo data again.

You can also create a new local account from the sign-in screen. New accounts start with a zero balance and get their own card number. Use a demo account to send a transfer to a newly registered account.

## Sign-In and Session Behavior

* Passwords are stored as `PBKDF2-HMAC-SHA256` hashes with a per-password random salt; plaintext passwords are not stored.
* Successful sign-in creates an eight-hour server-side session. The session ID is held in an `HttpOnly`, `SameSite=Strict` cookie.
* Mutating API calls require a session CSRF token (`X-CSRF-Token`). The server checks account ownership for reads and transfers.
* Customers can see and send from their own accounts. Recipient choices show only masked account identifiers belonging to other users.

## Transfer Limits and Statuses

Defaults can be changed with environment variables before launching the server:

| Setting | Default | Meaning |
| --- | --- | --- |
| `BANK_MIN_TRANSFER_KZT` | `100` | Minimum amount per transfer |
| `BANK_MAX_TRANSFER_KZT` | `1,000,000` | Maximum amount per transfer |
| `BANK_DAILY_LIMIT_KZT` | `2,000,000` | Maximum outgoing amount per customer per Kazakhstan local day (`UTC+5`) |
| `BANK_PENDING_SECONDS` | `3` | How long a successful request remains `Pending` before processing |

* The daily total includes `Pending` and `Completed` outgoing transfers across the customer’s accounts; `Failed` transfers do not count. The app shows the limit, amount used today, and remaining amount. Amount and limit checks are enforced by the server, not only by browser controls.
* Each transfer stores a unique reference and an optional description of up to 200 characters. A submitted transfer is first saved as `Pending`. A background worker then checks funds and atomically updates both balances, setting the status to `Completed`; if funds are insufficient, it sets `Failed` without moving money.
* A retry with the same reference and identical details returns the existing transfer. Reusing the reference with changed details is rejected (`409 Conflict`). `Pending` records are resumed after a server restart.
* Transfer references in **Recent Activity** are clickable. Selecting one opens transfer details in a pop-up dialog with the description, amount, recipient, reference, latest status, last checked time, and any failure reason or scheduled time. The seeded history contains both completed transfers and a failed insufficient-funds transfer (Dias T., ₸16,000), so both detail states can be demonstrated. Existing databases are not given extra sample transfers.
* Choose **Schedule for later** to set a future date and time in `UTC+5` and add a reminder note such as *“Send money to Aigul for utility bills.”* Scheduled transfers appear in **Recent Activity** and can be cancelled while their status is `Scheduled`. At the scheduled time, the server checks the current balance, amount limits, and that day’s remaining limit. It executes the transfer only if all checks pass; otherwise, it marks the schedule `Failed` and records the reason. Scheduled entries resume after a server restart.
* The **Audit Log** button appears only for the administrator (`aruzhan@example.test`). Clicking it opens the log; clicking it again hides the log. The server also rejects audit-log requests from every other account. The log lists readable records for sign-in, sign-out, transfer submission, retries, transfer completion or failure, scheduled-transfer creation or cancellation, transfer detail views, rejected transfer-limit attempts, and transfers flagged as suspicious.
* **Suspicious-transfer detector.** Before an ordinary transfer is saved, the server scores it from 0 to 100 using simple rules: more than 3× the customer's average non-failed transfer (+40), a large amount to a recipient the customer has never paid (+35; default threshold 100,000 KZT, set with `BANK_RISK_NEW_RECIPIENT_KZT`), and more than 5 transfers within 10 minutes (+25). The score and reasons are stored as `risk_score` / `risk_reason`, and a flagged transfer adds a *Transfer flagged as suspicious* audit event, shown in EN/RU/KK. The detector only flags: it never blocks or delays a transfer. Scheduled transfers are scored the same way at the moment they run, so a large amount cannot skip the check by being scheduled. Before sending, the confirmation dialog asks the server for a read-only preview (`POST /api/risk-check`, nothing is saved) and, if any rule matches, shows the customer a translated warning with the reasons; the customer can still confirm or go back.

## Send by Phone, Card or Saved Recipient

The **Send by** switch on the transfer form chooses how the recipient is given: a saved recipient from the list, a phone number, or a card number. Only the selected method is sent to the server. For a phone or card, the app looks up the recipient after typing stops and shows their name before confirmation. To stop anyone collecting names by trying many numbers, each user may make at most 20 such checks a minute and 100 an hour; after that the server answers `429` with a translated message until the window passes. An unknown or malformed card, or sending to your own card from the same account, is rejected without creating a transfer. Transfers by card can also be scheduled.

## Term Deposits

The **Deposits** tab opens a term deposit from one of the customer's accounts:

| Term | Annual rate |
| --- | --- |
| 3 months | 13% |
| 6 months | 14% |
| 12 months | 15% |

Opening moves the amount from the account once per reference (a retry does not debit twice) and shows the maturity date. Interest is simple, grows with time and is rounded down to whole tiyn. Closing after maturity returns the principal plus full interest; closing early returns only the principal and asks for a second click because interest is lost. If the maturity day does not exist in a shorter month, the last day of that month is used. Customers cannot see or close each other's deposits.

## Administrator Panel

The **Admin** tab is visible only to the administrator (`aruzhan@example.test`); the server rejects admin requests from everyone else, also when the role is removed during an open session. The panel shows:

* a summary: number of users, transfers, waiting scheduled transfers, suspicious transfers, and today's completed transfers and amount;
* the user list with contacts and masked card numbers (no password hashes or balances), with **user management**: create a customer or administrator, edit name, phone and role, block and unblock, and delete. A user with money or history is blocked instead of deleted, so balances and history stay correct; a blocked user is signed out, cannot sign in or receive transfers, and their scheduled transfers are cancelled. The administrator cannot block or demote themselves;
* one **search** box over users (name, email, phone, card, account), transfers and deposits, with at most ten results per group and full card numbers never shown;
* all transfers and scheduled instructions, newest first, with filters by status, a *suspicious only* filter with the risk reasons, search by name, reference or description (Cyrillic in any case), and paging.

## Languages and Transfer Statistics

After sign-in, the top navigation separates **Overview** (balance, transfer form and history) from **Statistics** (weekly/monthly totals and monthly highlights), **Deposits**, and **Admin** for the administrator. Switching tabs preserves entered form values and filters. Both tabs are translated into EN/RU/KK and support arrow keys, Home and End. Statistics load when opened, refresh while visible and retain the last valid result between tabs; signing out clears the data and resets navigation to Overview. Transfer details and personal information remain accessible from Statistics.

The EN / RU / KK buttons switch languages in one click before and after sign-in. English (`en`), Russian (`ru`), and Kazakh (`kk`) cover the main forms, transfer statuses, errors, history, details and receipts. The choice is saved in the current browser. Names and notes entered by users are kept as written. Currency remains KZT; displayed operation times and scheduling use UTC+5. Kazakh month names have an explicit fallback for browsers with incomplete locale data.

Scheduled transfers and history filters use the application's own localized date controls, so the browser's language cannot supply a conflicting date placeholder or calendar. English shows `DD/MM/YYYY` (with `HH:mm` for scheduling); Russian and Kazakh show day-month-year separated by dots, with localized placeholder letters, month/day names and actions. Dates can be typed or selected from the calendar. Changing language preserves the chosen day and time. Internally, filters compare ISO dates and scheduling sends `YYYY-MM-DDTHH:mm`, still interpreted as UTC+5. Impossible dates and incomplete times are rejected; the calendar supports arrow keys, Escape, Apply and Clear.

The dashboard shows two separate totals across all accounts owned by the signed-in customer:

* **This week:** successful outgoing amount and count since Monday 00:00, UTC+5.
* **This month:** successful outgoing amount and count since the first day of the month, 00:00, UTC+5.

Monthly highlights show the **largest individual transfer**, **smallest individual transfer** (amount, recipient and time), and **most frequent recipients by number of transfers**. If recipients share the highest count, all are shown. Transfers to different accounts of the same recipient are grouped together. Equal largest/smallest amounts choose the earliest completed transfer, then reference, for a stable result.

Only outgoing `Completed` ledger entries count. Incoming, `Pending`, `Failed`, `Scheduled` and `Cancelled` entries do not. A scheduled transfer enters the statistics once, after successful execution. Empty totals are zero; missing highlights show a translated empty state. Seeded demo transfers are included when they fall in the period.

Statistics come from authenticated `GET /api/analytics`, over the complete ledger, independently of the history panel and its filters. The response contains `currency`, `timeZone`, `asOf`, `week` and `month`. Both periods contain inclusive `start`, exclusive `end`, `totalAmount` (KZT) and `count`. `month` also contains `largest`, `smallest` and `frequentRecipients`. No completion after `asOf` is counted.

### Completion Dates and Existing Data

New successful transfers save an immutable `completed_at` in the same transaction as the balance changes. Viewing a finished transfer does not change its recorded decision time. The database upgrade preserves balances and history.

For older completed records, migration uses an available successful audit event or the matching completed schedule's timestamp; otherwise it uses the original creation time. Older versions overwrote `checked_at` when details were opened, so it cannot reliably recover historical completion time. The creation-time fallback can affect classification of an old transfer near a week/month boundary. New transfers have an exact completion time.

### Requirements and Acceptance Criteria

| ID | Rule | How to accept it |
| --- | --- | --- |
| LANG-01 | Three languages on the same application | Switch EN → RU → KK on sign-in and in the dashboard; labels, statuses, errors and receipts use the chosen language. |
| LANG-02 | Language persists without losing form data | Switch with a partially filled form; values remain. Refresh; the selected language remains. |
| LANG-03 | Dates stay readable and use UTC+5 in every language | Check operation dates, the statistics month and scheduled audit details in EN/RU/KK, including midnight and year rollover; Kazakh months must not appear as `M11`. |
| LANG-04 | Form validation uses the selected interface language | In a Russian-language browser, select KK and enter an amount below/above the limits, an invalid decimal, an empty required field, invalid email, short password or invalid scheduled time. Native validation messages must use KK before submission and after further editing. Repeat in RU/EN, switch languages with an invalid value, then correct it and confirm the form is usable. Changes to server limits and recipient options must refresh validity too. |
| LANG-05 | Date entry and calendars follow the interface language | With a Russian-language browser, EN displays `DD/MM/YYYY HH:mm` and English month/day/action labels in scheduling and both history filters. Switch to RU/KK without changing the chosen instant. Test a leap day, an impossible date, keyboard selection, Escape/Apply/Clear, and ISO submission with UTC+5. |
| LIM-01 | Amount boundaries and daily allowance are enforced by the server | With default settings, reject below 100 KZT and above 1,000,000 KZT; include Pending and Completed requests created in the current UTC+5 day toward 2,000,000 KZT across the customer's accounts. Failed requests do not consume allowance. |
| LIM-02 | Invalid inputs never select an unintended account or crash a handler | Both transfer endpoints return 400 for fractional/boolean/out-of-range account IDs and oversized/nonfinite amounts, without creating a transfer or timer. Integer IDs and integer strings remain accepted. |
| STAT-01 | Week and month are separate calendar periods in UTC+5 | A successful transfer before Monday but within this month increases only the monthly total. Test Sunday/Monday, month and year boundaries. |
| STAT-02 | Only successful outgoing transfers count | Compare totals with the ledger including incoming, pending, failed and cancelled examples; none of those increases the totals. |
| STAT-03 | Correct sums and counts | Two successful transfers of 1,000 and 2,000 KZT in both periods give 3,000 KZT and count 2 in each. |
| STAT-04 | Monthly extrema are individual transfers | In that example, smallest is 1,000 KZT and largest is 2,000 KZT, with their recipient and date. |
| STAT-05 | Frequency means number, not money | Three transfers to A beat two transfers to B even if B received more money. Equal highest counts show all tied recipients. |
| STAT-06 | Statistics are complete and private | More than 50 matching transfers all count; a second customer cannot see the first customer's totals. |
| STAT-07 | Scheduled success counts once | Create a schedule: no change. Execute: amount/count increase once. Execute the worker again: no extra increase. |
| STAT-08 | Reading does not rewrite completion time | Open a completed transfer repeatedly; its completion time and statistics stay unchanged. |
| STAT-09 | Refresh failures and session changes preserve correctness | A network error retains the last successful figures with a warning; sign-out clears them, and a late response from the previous session cannot restore them. |
| SCH-01 | Scheduling reserves neither balance nor daily allowance | After creation, balances and used daily limit remain unchanged. |
| SCH-02 | Execution rechecks current conditions | Reduce funds or exhaust the daily limit after scheduling; execution fails with a reason and no balance changes. |
| SCH-03 | Only the owner can cancel a Scheduled entry | Owner cancellation succeeds before processing; foreign and already-final requests cannot cancel it. |
| SCH-04 | Restart resumes persisted work | Pending transfers and Scheduled entries are rescheduled; terminal entries are not sent again. |
| SCH-05 | Scheduling respects its exact time boundaries | Reject less than 30 seconds or more than 365 days ahead. Round the form's earliest selectable minute upward and preserve fractional seconds submitted through the API. Invalid timezone/date overflow returns 400. |
| UI-01 | Layout works on desktop and phone | Cards, forms and actions remain readable at desktop and 390px phone width in all languages. |
| UI-02 | Statistics refresh preserves keyboard position | Focus the smallest-transfer detail button when smallest and largest are the same transfer; refreshing or changing language keeps focus on that same button. |
| UI-03 | Background polling keeps unchanged actions usable | Focus Cancel in a scheduled-transfer notice or a history row; polling keeps the existing button. A translated notice restores focus to the same action. |
| CONF-01 | Every transfer is reviewed before it is sent | **Send transfer** / **Schedule transfer** opens a *Check your transfer* dialog with the source account, recipient (or phone), amount, time (*Send now* or the UTC+5 schedule), description/reminder and reference. No API request is made until **Confirm and send** / **Confirm and schedule**; the server receives exactly the reviewed values once, even on a double click. **Back to edit**, Escape and sign-out send nothing and keep the form data. The dialog follows EN/RU/KK and escapes user text. |
| UI-04 | Top navigation separates Overview and Statistics without losing work | Fill a transfer and history filter, open Statistics, change language and return. Values remain; one tab/panel is selected. Verify keyboard navigation, details, refresh after a successful transfer, and fresh Overview after another user signs in. |

### Field Mapping: Form → API → Database

| Meaning / form | API JSON | Database | Rule |
| --- | --- | --- | --- |
| Transfer reference | `requestId` | `request_id` | New requests use `TR-` + 32 uppercase hexadecimal characters. The same reference links a completed schedule to its ledger entry. |
| Selected sender account | `fromAccountId` | `sender_account_id` | Positive integer ID in SQLite's signed 64-bit range; must belong to the signed-in user. No boolean or fractional coercion. |
| Recipient account | `toAccountId` | `recipient_account_id` | Same ID validation; must exist and differ from the sender account. |
| Amount entered in KZT | `amount` | `amount_cents` | Stored as integer tiyn: 100.50 KZT → 10050. No currency exchange. |
| Ordinary transfer description | `description` | `transfers.description` | Optional, up to 200 characters. |
| Scheduled reminder note | POST `reminderNote`; response `description` | `scheduled_transfers.reminder_note` | Copied to the successful ledger entry's description; it is a note, not a notification. |
| Scheduled date/time | `scheduledFor` | `scheduled_for` | Input without an offset means UTC+5; stored timestamps include a timezone. Minimum 30 seconds ahead, maximum 365 days. |
| Created | `createdAt` | `created_at` | Creation of the record; for a successful schedule's ledger entry, its execution time. |
| Last checked/decision | `checkedAt` | `checked_at`, or schedule `updated_at` | Pending lookups may refresh it; terminal lookups preserve it. |
| Successful completion | `completedAt` | `transfers.completed_at` | Immutable completion timestamp used for statistics; null until successful. Historical fallback described above. |
| Operation state | `status` | `status` | Canonical English values remain unchanged in API/DB; only displayed labels are translated. |
| Failure explanation | `failureReason` | `failure_reason` | Displayed in the selected language for known system reasons; no balance change on failure. |

Ordinary status flow: `Pending → Completed / Failed`. Schedule flow: `Scheduled → Completed / Failed / Cancelled`.

Ordinary retries with the same reference and identical fields return the existing transfer (`200`); changed fields return `409`. Scheduled creation currently rejects any reused reference (`409`), including an identical payload. Retrying a worker never moves money twice. These are intentionally documented as different API contracts.

### Implementation Decisions and Assumptions

* Keep the existing Python/SQLite and single-page client for a small local coursework demo; no new service or framework is required. Translation dictionaries stay beside the interface for the team to maintain.
* Use server-side aggregation instead of adding up visible history rows, so history display limits or filters cannot truncate statistics. Integer-tiyn aggregation preserves monetary precision.
* Use calendar weeks/months in UTC+5 rather than rolling 7/30-day windows, matching the agreed separate week/month totals. Highlights remain monthly.
* Rank recipients by count rather than total amount, matching the revised requirement. Keep every tied leader rather than arbitrarily hiding one.
* Refresh statistics with account activity. Keep the last valid result on a temporary network failure and show a translated refresh error; never substitute an error with a zero total. User data is cleared on sign-out.
* Preserve existing balances/history and run automated checks only against temporary databases. New database fields are added through repeatable migration.

## Automated Testing

The project includes an automated test suite that runs against an isolated temporary SQLite database without touching `banking.sqlite3`.

### Run Tests

From the repository root:

```powershell
python -m unittest discover -s tests -t . -v
```

With Node.js installed, run the dependency-free JavaScript checks for translation coverage, form behavior, async statistics, keyboard focus, the admin and deposit tabs and syntax:

```powershell
node --test tests/test_ui.cjs tests/test_analytics_ui.cjs tests/test_date_picker.cjs tests/test_features_ui.cjs tests/test_admin_search_ui.cjs
```

Both commands only use temporary databases, so they can be run while the demo server is open.

### Covered Verification Areas

* **Transfer Lifecycle & Atomicity (`test_01` – `test_04`):** `Pending` creation, atomic debit/credit to `Completed`, rollback on insufficient funds (`Failed`), and self-transfer rejection.
* **Idempotency & Request Reference Control (`test_05` – `test_08`):** Strict `TR-<32 hex>` format validation, duplicate retry protection (`200 OK` without double debit), and payload mismatch rejection (`409 Conflict`).
* **Security, Sessions & Access Isolation (`test_09` – `test_12`, `test_24`):** Salted `PBKDF2-HMAC-SHA256` password hashing, unauthenticated rejection (`401`), CSRF enforcement (`403`), IDOR protection across user accounts, and access checks on the actual audit-log endpoint.
* **Limits & Data-Quality Audit (`test_13` – `test_16`):** Min/max boundary checks (`100` – `1,000,000 KZT`), daily `UTC+5` limit calculation, invalid amount rejection (`E3 Validity`), and 5-minute stale `Pending` detection (`E5 Timeliness`).
* **Database Integrity & Reconciliation (`test_17` – `test_23`):** Foreign key enforcement, `CHECK` constraints, pending recovery after restart, ledger balance conservation, `/api/next-id` format verification, and recipient privacy masking.
* **Analytics (`test_analytics.py`):** calendar boundaries, exact totals and extrema, recipient frequency/ties, user isolation, complete history and statistics beyond 50 entries, immutable completion time and non-destructive migration.
* **Suspicious-transfer detector (`test_fraud.py`):** each rule's threshold (above 3× average, exactly 3× not flagged, new vs known recipient, burst of more than 5 transfers in 10 minutes and older transfers excluded), failed transfers not lowering the average, combined scores, the audit-log flag, and that a flagged transfer is still processed; scheduled transfers are scored when they run; the `/api/risk-check` preview agrees with the saved result, finds recipients by card or phone, rejects unknown or own recipients and saves nothing.
* **Scheduled transfers (`test_scheduled.py`):** deferred debit, cancellation, execution-time checks, retry safety and restart recovery.
* **Input boundaries (`test_limits.py`):** strict account IDs, oversized/nonfinite amounts, no unintended records/timers on rejection and inclusive/exclusive UTC+5 day boundaries.
* **Cards and phone transfers (`test_cards.py`):** unique demo phone and card numbers that survive a restart, a new card on registration, transfers by card (immediate and scheduled), unknown or malformed cards rejected without a transfer, no sending to your own card from the same account, and the recipient name shown before confirmation.
* **Term deposits (`test_deposits.py`):** opening moves money once per reference, interest grows with time, early closing returns only the principal, closing after maturity pays interest once, end-of-month maturity dates, invalid deposits rejected, and customers cannot see or close each other's deposits.
* **Administrator panel (`test_admin.py`):** only the administrator can use the endpoints (also when the role is removed during an open session), the user list has no secrets, the summary matches the database, status/suspicious filters, search with Cyrillic in any case, paging without overlaps and invalid filters rejected.
* **User management (`test_admin_crud.py`):** only an administrator with a valid token can manage users, created customers get an empty account and can sign in, bad or duplicate details are rejected, the administrator cannot lock themselves out, blocking signs the user out and stops sign-in, incoming transfers and schedules while keeping money and history, users with money or history are blocked instead of deleted, and an old database gets the new column without losing users.
* **Admin search (`test_admin_search.py`, `test_admin_search_ui.cjs`):** only the administrator can search, queries of 2–100 characters, users found by email, phone, card and account, deposits by reference, owner and status, no full cards or password hashes in results, at most ten results per group, and special characters treated as plain text.
* **Access control and configuration (`test_security.py`):** every server endpoint is listed and checked for a session, CSRF token of the same session, admin-only routes, expired sessions, no other customers' private data in responses, secure cookie flag only on HTTPS, password-reset links that stop working after a change, hidden query strings in the log, and `.env.example`/`.gitignore` contents.
* **Recipient check limit (`test_recipient_lookup_limit.py`):** 20 checks a minute and 100 an hour per user, found and not-found checks both count, other users are not affected, the risk preview counts too, transfers themselves are not limited, and a restart starts the count again.
* **Sign-in limit (`test_login_limit.py`):** 5 failed attempts in 15 minutes per email or IP, the sixth is blocked even with the right password, the block ends after 15 minutes, survives a restart, is audited once, and a forwarded IP is only trusted behind a configured proxy.
* **Demo data and ledger (`test_seed.py`):** a new database gets complete demo users and a history over several weeks with every outcome, a restart adds nothing, demo cards are never valid real card numbers, and every account reconciles with its ledger entries after transfers, deposits, registration and deletion; a changed balance is detected.
* **Admin, deposit and send-by screens (`test_features_ui.cjs`):** the admin tab is hidden from customers, filters send canonical values and ignore late answers, the deposit confirmation sends once, early closing needs a second click, phone lookup waits until typing stops, switching the send-by method clears the old preview, and every tab follows the chosen language.
* **UI behavior (`test_ui.cjs`, `test_analytics_ui.cjs`):** preserved form values and canonical statuses, language-aware dates/validation, hidden-field constraints, safe rendering, stale-response isolation and statistics refresh recovery. These tests execute application JavaScript with lightweight DOM adapters; browser layout is checked separately.
* **Transfer confirmation (`test_ui.cjs`, CONF-01):** no transfer is sent before confirmation (only the read-only risk check runs), an unusual transfer shows a translated warning but can still be sent unchanged, a late risk answer for a closed dialog is ignored, the reviewed snapshot is sent once, cancel/Escape/sign-out send nothing, scheduled details and translations, escaping of user text; after a successful transfer the next one gets a new reference (no false `409`), while a resend after a network error keeps the same reference (no double debit).
* **Date controls (`test_date_picker.cjs`):** strict localized/ISO parsing, Gregorian leap years, minute precision, language roundtrips and results independent of four operating-system timezones. UI integration additionally checks ISO filtering/submission values and scheduling bounds.

Backend verification on 25 November 2026: **64 Python tests passed**. The subsequent frontend verification passed **31 JavaScript checks**, including validation before submission, repeated edits, language changes and dynamic constraints. Browser checks covered EN/RU/KK switching and persistence, preserved form input, localized Kazakh dates, desktop/390px/320px layout widths, successful transfers, safe retries, failed transfers, scheduled cancellation and keyboard focus during polling. Two successful transfers of 100.33 and 200.67 KZT added exactly 301 KZT to the seeded 10,000 KZT total; the failed 150,000 KZT transfer and cancelled 500 KZT schedules changed neither statistics nor daily usage. The validation follow-up reproduced Russian native tooltips under KK, verified translated amount/email/password/date messages in the browser, and confirmed that correcting an amount allows a transfer again. Browser checks used a separate temporary demo database, not the user's saved balances.

Date-control follow-up on 26 November 2026: **44 JavaScript checks and the public-asset allowlist/MIME test passed**. Browser checks verified localized placeholders/months/weekdays/actions, selection and preservation across EN/RU/KK, Escape and arrow keys, history filtering/clearing, and calendar fit at 1280px, 390px and 320px. A temporary-database schedule entered as `27.11.2026 14:35` sent `2026-11-27T14:35` and was stored as `2026-11-27T09:35:00+00:00`, then cancelled.

Final pre-defense verification on 29 November 2026 (current `main`): **74 Python tests passed** (including 10 fraud-detector tests) and **61 JavaScript checks passed**. Browser checks on a fresh temporary database covered sign-in (seeded balance 90,000 KZT), the transfer confirmation dialog, a 95,000 KZT transfer that failed for insufficient funds and was flagged as suspicious without changing the balance, a completed 500 KZT transfer, a second transfer after a completed one using a new reference, a safe retry without a second debit, a scheduled 700 KZT transfer cancelled without a balance change, the audit log in EN/RU/KK, and Statistics in KK (10,500 KZT and 2 transfers; failed and cancelled entries excluded). No browser console errors were reported.

Verification on 2 December 2026 (current `main`, after the move to `src/`, `tests/` and `seed/`): **149 Python tests passed** and **86 JavaScript checks passed** (4 files). On the running demo with seeded data we also checked: every private endpoint returns `401` without sign-in and a change without the CSRF token returns `403`; `GET /api/analytics` returns a week from Monday 00:00 and a month from the 1st 00:00 in UTC+5, and its totals match the completed outgoing transfers in the database (2 transfers, 16,300 KZT for both periods); each account balance equals the sum of its ledger entries; there are no negative balances, foreign-key errors or `Pending` transfers older than 5 minutes (E5). The Statistics tab showed the same numbers with no console errors.

Detector follow-up on 2 December 2026: scheduled transfers are now scored when they run, and the confirmation dialog warns about unusual transfers. **154 Python tests passed** (5 new detector tests) and **88 JavaScript checks passed** (2 new confirmation tests).

Final verification on 9 December 2026 (current `main`): **189 Python tests passed** and **102 JavaScript checks passed**. New since the previous check: admin user management, admin search, the limit on recipient checks by phone or card, and security tests that only the administrator can manage users and search (`403` for a customer, `403` without a valid CSRF token).

## Security, Privacy & Ethics Compliance

| Dimension | Implemented Control | Verification / Evidence |
| --- | --- | --- |
| **Threats (Credentials & Sessions)** | Salted `PBKDF2-HMAC-SHA256` password hashing, `HttpOnly; SameSite=Strict` cookies, and mandatory `X-CSRF-Token` validation. | `test_09`, `test_10`, `test_11` |
| **Threats (Access Control / IDOR)** | Server-side ownership checks on accounts, transfers, and restricted access to the system **Audit Log**. | `test_12`, `test_24` |
| **Threats (Guessing phones or cards)** | Each user may check a recipient by phone or card at most 20 times a minute and 100 times an hour (`429`, message in EN / RU / KK), so the names of customers cannot be collected by trying many numbers. | `tests/test_recipient_lookup_limit.py` |
| **Threats (Password guessing)** | 5 failed sign-ins in 15 minutes per email or IP block sign-in for 15 minutes (`429`) and add an audit event. | `tests/test_login_limit.py` |
| **Threats (Physical Terminal, proposed)** | A future branch terminal would use a `PCI-PTS` encrypted PIN pad and USB device whitelisting. | Hardware & security plan from our semester labs (Lab 5–6) |
| **Privacy (Data Minimization)** | Recipient lists display only masked account numbers (`KZ•• 1042`) without exposing full account details or balances. | `GET /api/recipients`, `test_23` |
| **Ethics (Financial Accuracy)** | All amounts are stored and processed in integer tiyns (`1 KZT = 100 tiyn`) with `CHECK(balance_cents >= 0)` to prevent rounding or overdraft errors. | `test_15`, `test_17`, `test_20` |
| **Ethics (Transparency & Fault Resilience)** | Idempotent `request_id` prevents accidental double charges; stale `Pending` records (`> 5 min`) are flagged under Rule E5; digital receipts remain printable/exportable. | `test_06`, `test_16` |

## Emerging Technologies in IS

The demo is intentionally a small, local system. The table below shows how current emerging technologies relate to it. Items marked **Implemented** exist in this repository; items marked **Proposed** are design ideas for a production version and are not part of the code.

| Technology | Relevance to Internet Banking | Status in this project |
| --- | --- | --- |
| **Biometric authentication** | Fingerprint verification as a second factor at the branch terminal, with PIN as fallback | Proposed (terminal plan, Lab 5–6) |
| **Encrypted PIN entry (PCI-PTS)** | Protects PIN capture at physical terminals | Proposed (terminal architecture) |
| **Idempotent APIs / event-style processing** | Safe retries and no double charges via `request_id` and a background worker | **Implemented** (`server.py`, `test_05` – `test_08`) |
| **Automated data-quality monitoring** | Detects stale `Pending` transfers (E5) and balance drift via ledger reconciliation | **Implemented** (`test_16`, `test_20`) |
| **Fraud detection** | Flag unusual amounts, frequency or recipients before money moves | **Implemented** as rule-based risk scoring (`assess_risk` in `server.py`, `test_fraud.py`); an AI/machine-learning model trained on the ledger and audit log is Proposed |
| **Open banking APIs** | Controlled third-party access to account data with customer consent | Proposed |

## Business/IT Strategy: Planning & Implementation

Suggested rollout path if this demo were evolved into a real service:

| Phase | Goal | Main Activities | Success Check |
| --- | --- | --- | --- |
| **1. Pilot (current)** | Prove core transfer logic | Local demo, automated tests, ledger reconciliation | All tests pass; balances match ledger |
| **2. Hardening** | Production-grade security and data | Move to a managed database, HTTPS, rate limiting, monitoring, independent security review | No critical findings; audit trail complete |
| **3. Branch rollout** | Add physical channel | Terminals with PCI-PTS PIN pad, USB whitelisting, receipt printer with digital-receipt fallback | Terminal TCO within the proposed budget of 4.5 million KZT per terminal (estimate: about 4.2 million over 5 years, see [Terminal TCO analysis](docs/terminal_tco.md)) |
| **4. Scale & extend** | New services | Open-banking APIs, fraud analytics, support tooling | Measured reduction in failed/duplicate transfers and support tickets |

**Key risks and mitigations**

| Risk | Mitigation |
| --- | --- |
| Double charge on network retry | Unique `request_id`; identical retries return the existing transfer |
| Balance inconsistency | Atomic updates, `CHECK` constraints, ledger reconciliation, E4 consistency rules |
| Stale or stuck transfers | E5 freshness rule (`Pending` > 5 min flagged); pending recovery after restart |
| Unauthorized access | Server-side ownership checks, CSRF tokens, restricted audit log |
| Hardware failure (printer out of paper) | Plan B: digital/printable receipt |

## Responsible Use of AI

Which AI tools we used, for what, and what we checked or changed is described in [`AI_USAGE.md`](AI_USAGE.md). The demo itself contains no AI component and handles no real customer data.

## Final Defense Demo Script (suggested order)

1. Start the server (`python src/server.py`) and sign in as `aruzhan@example.test`.
2. Send a transfer and show `Pending` → `Completed`; open the transfer details dialog.
3. Retry with the same reference to show no double debit; change the details to show `409 Conflict`.
4. Send an amount above the balance to show `Failed` without balance change.
5. Use **Send by → Card** (for example Dias T., `4400 4300 8821 8821`) and show that the recipient's name appears before confirmation; try an unknown card to show it is rejected.
6. Schedule a transfer for later and cancel it.
7. Open a 3-month deposit on the **Deposits** tab, then close it early and show that only the principal is returned.
8. Open the **Admin** tab: summary, search for a user by phone or card, block and unblock a customer, the *suspicious only* filter (two seeded transfers are flagged) and the transfer search.
9. Open the **Audit Log** and show that the server rejects it for a customer (for example `dias@example.test`).
10. Switch EN → RU → KK and refresh to show that the language is remembered.
11. Open **Statistics** and compare the week/month totals and the largest/smallest/frequent-recipient cards with the completed outgoing transfers in Recent Activity.
12. Run `python -m unittest discover -s tests -t .` and the `node --test` command from [Run Tests](#run-tests) and show the results.
13. Present the terminal plan (PCI-PTS PIN pad, USB control) and the [TCO analysis](docs/terminal_tco.md).
14. Open the live demo at https://internet-banking-bis.onrender.com and repeat a transfer by phone there.

## Demo Scope

This is a coursework demo. It does not connect to a real bank, moves no real money and has no bank-grade monitoring. Use only the fictional demo data; do not enter real personal or card details.

* **Local run.** By default the server binds to `127.0.0.1`, so it is reachable only from your own computer.
* **Online demo.** [`render.yaml`](render.yaml) deploys the same code as a free Render web service at `https://internet-banking-bis.onrender.com`. There the server listens on `0.0.0.0` behind Render's proxy (`BANK_TRUSTED_PROXY_HOPS=1`), the session cookie gets the `Secure` flag because `BANK_PUBLIC_URL` starts with `https://`, and `BANK_RESET_RATE_KEY` is generated by Render. The free plan's disk is temporary: after a restart the database is created again from `seed/`.
* **Password reset email.** *Forgot password?* sends a reset link only when the `BANK_SMTP_*` settings from [`.env.example`](.env.example) are set. Without them the server answers that password reset email is not configured, and nothing is sent. There is no email verification at registration.
