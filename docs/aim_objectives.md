# Aim and Objectives

## Problem and users

**Who has the problem.** Retail bank customers in Kazakhstan who send money to family, friends and landlords from a phone or laptop, often on a slow mobile connection.

**What the problem is.** When the bank answers slowly, a customer cannot tell whether the transfer went through, so they press *Send* again and may be debited twice. They also do not see a clear status (pending, completed, failed) or a receipt, and they cannot easily check who will receive the money before confirming.

**Why it matters.** A double debit or a transfer to the wrong person costs the customer money and trust, and costs the bank support time.

## Aim

Build a demo internet bank in which a customer can send money safely, check its status and trust that every balance and record is accurate.

## Objectives

Each objective can be checked in the running system or by an automated test in [`internet-banking-demo_2/tests/`](../internet-banking-demo_2/tests/).

| # | Objective | How it is checked |
|---|---|---|
| O1 | A repeated request with the same transfer reference never debits the account twice. | `test_06_identical_retry_is_idempotent`, `test_07_reusing_reference_with_other_details_returns_409` in `test_bank.py` |
| O2 | Every transfer shows one of the statuses Pending, Completed, Failed, Scheduled or Cancelled, and has a downloadable receipt. | `test_01_transfer_starts_pending_and_moves_no_money`, `test_02_worker_completes_transfer_atomically`; *Recent activity* table and *View details* in the app |
| O3 | A transfer below 100 KZT, above 1,000,000 KZT, or above the daily limit of 2,000,000 KZT (UTC+5 day) is rejected without moving money. | `test_13_min_max_limits_with_boundaries`, `test_14_daily_limit_counts_pending_completed_but_not_failed`, `test_limits.py` |
| O4 | The customer can send money by phone number, by card number or to a saved recipient, and sees the recipient's name before confirming. | `test_cards.py`; send-by switch and confirmation dialog in the app |
| O5 | The interface is fully available in English, Russian and Kazakh, and switching language keeps the entered data. | `test_ui.cjs` (same keys in all three languages; language switch preserves the form) |
| O6 | The customer can open a 3, 6 or 12-month term deposit and close it with the correct payout. | `test_deposits.py` |

## Scope

In scope: sign-in and registration, transfers (instant and scheduled), limits, transfer history with search and filters, statistics, deposits, audit log, three languages.

Out of scope: real money, connections to other banks, card payments in shops, mobile apps.
