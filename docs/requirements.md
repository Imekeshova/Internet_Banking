# Requirements and Traceability

This table connects each requirement to the screen where it can be seen and the automated test that checks it. The first requirements come from our earlier labs (problem statement, transfer requirements and data-quality audit); later rows were added as the system grew.

Tests are in [`tests/`](../tests/). Run them with `python -m unittest discover -s tests -t .` and `node --test tests/*.cjs` from the repository root.

## Transfers

| Requirement | Acceptance criteria | Screen | Test |
|---|---|---|---|
| **Unique transfer reference.** Every new transfer gets its own request ID. | The ID has the form `TR-` + 32 hexadecimal characters; another format is rejected. | Transfer form → *Transfer reference* | `test_bank.py`: `test_05_invalid_request_id_format_rejected`, `test_21_next_id_matches_accepted_reference_format` |
| **One-time processing.** A retry with the same reference must not move money again. | The same reference with the same details returns the existing transfer and makes no second debit; the same reference with other details returns 409. | Notice → *Retry same request* | `test_06_identical_retry_is_idempotent`, `test_07_reusing_reference_with_other_details_returns_409`, `test_08_worker_ignores_already_processed_transfer` |
| **Visible status.** The customer can see whether a transfer is pending, completed or failed. | A new transfer starts as Pending with no money moved; the worker completes it atomically or fails it with a reason. | *Recent activity*, *Transfer details* | `test_01_…`, `test_02_…`, `test_03_insufficient_funds_fails_without_moving_money` |
| **Transfer limits.** Minimum 100 KZT, maximum 1,000,000 KZT per transfer, 2,000,000 KZT per day. | Limits are checked on the server; the day starts at 00:00 UTC+5; failed transfers do not use the daily limit. | Limits line under the transfer form | `test_13_…`, `test_14_…`, `test_limits.py` |
| **Confirmation before sending.** The customer reviews the transfer before it is sent. | No transfer reaches the server before *Confirm and send* (only a read-only risk check); an unusual transfer shows a warning with the reasons but can still be sent; a double click sends once; *Back to edit*, Escape and sign-out send nothing; after a successful transfer the next one gets a new reference, after a network error the same reference is kept. | Confirmation dialog | `test_ui.cjs`: *Confirming sends the reviewed snapshot exactly once*, *After a successful transfer, editing and sending again uses a new reference instead of a 409*, *After a network error, sending again keeps the same reference so it cannot debit twice* |
| **Send by phone, card or saved recipient.** | Only the selected method is used; the recipient's name is shown before confirmation; an unknown or invalid card is rejected without a transfer. | *Send by* switch | `test_cards.py`; `test_ui.cjs`: *Only the selected send-by method is used* |
| **Scheduled transfers.** A transfer can be planned for a later date and cancelled before it runs. | Creating a schedule does not debit; at the due time the server checks balance and limits again; a cancelled schedule cannot move money. | *When → Schedule for later* | `test_scheduled.py` |

## Customer information

| Requirement | Acceptance criteria | Screen | Test |
|---|---|---|---|
| **Search and filters.** Find transfers by recipient, description, reference, status, date and amount. | Filters work together and keep the canonical status values in every language. | *Recent activity* filters | `test_ui.cjs`: *Status filtering preserves canonical API values* |
| **Statistics.** Weekly and monthly totals of successful outgoing transfers. | Week starts on Monday and month on the 1st, in UTC+5; only completed outgoing transfers count. | *Statistics* tab | `test_analytics.py` |
| **Three languages.** English, Russian and Kazakh. | Every text exists in all three languages with the same placeholders; switching language keeps entered data. | *EN / RU / KK* buttons | `test_ui.cjs`, `test_analytics_ui.cjs`, `test_date_picker.cjs` |
| **Term deposits.** Open a 3, 6 or 12-month deposit and close it. | Opening moves the amount from the account once per reference; closing after maturity pays principal + interest, closing early returns the principal only. | *Deposits* tab | `test_deposits.py` |

## Security and data quality

| Requirement | Acceptance criteria | Screen | Test |
|---|---|---|---|
| **Sign-in and ownership.** A customer sees and uses only their own accounts. | Requests without a session return 401; changes need a CSRF token; other customers' data is not returned. | Sign-in page | `test_10_…`, `test_11_…`, `test_12_account_ownership_and_data_isolation`, `test_deposits.py`: *customers cannot see or close each other's deposits* |
| **Exact money.** Amounts are stored as whole tiyn (1 KZT = 100 tiyn). | No rounding loss; database constraints reject negative balances and non-positive amounts. | — | `test_17_database_constraints_enforced`, `test_25_ethics_integer_tiyn_precision_and_no_rounding_loss` |
| **Consistency between status and posting.** | Balances can be reconciled with completed transfers per account. | — | `test_20_ledger_reconciliation_per_account_and_total` |
| **Suspicious-transfer detection.** Unusual transfers are flagged for review. | Score 0–100: more than 3× the customer's average (+40, exactly 3× is not flagged), a large amount to a new recipient (+35), more than 5 transfers in 10 minutes (+25); failed transfers do not lower the average; the score and reasons are saved and written to the audit log; scheduled transfers are scored when they run; the customer sees a warning before confirming; a flagged transfer is still processed. | *Admin → Suspicious only*, *Audit log*, confirmation dialog | `test_fraud.py`; `test_admin.py`: *suspicious filter explains the score*; `test_ui.cjs`: *An unusual transfer shows a translated warning in the confirmation, but can still be sent* |
| **Timeliness.** No transfer stays Pending for long. | Pending transfers are processed and resume after a server restart. | — | `test_16_no_stale_pending_transfers_e5_timeliness`, `test_18_pending_transfers_resume_after_restart` |
