# Competitor Analysis and SWOT

Our project is a student demo, not a commercial bank. We compare it with three real banking apps in Kazakhstan to show which ideas we took and where our demo is different.

## Competitors

| Competitor | What they do well | Weak points | How we are different |
|---|---|---|---|
| **Kaspi.kz** (Kaspi Bank super app) | Transfers by phone number in a few taps; shows the recipient's name before sending; payments, shopping and loans in one app; very large user base. | Very many features in one app, which can be hard for new or older users; when the service is slow, customers cannot always see whether a transfer was completed. | A simple interface focused on transfers. Every transfer has a visible reference and status, and a repeated request with the same reference is never debited twice. |
| **Halyk Homebank** (Halyk Bank) | Large bank with a full set of products: accounts, cards, deposits and payments; strong trust from customers. | The interface has many menus and screens; some actions need several steps. | Fewer screens: transfer, history, statistics and deposits are each one tab. Limits are shown next to the transfer form before the customer sends money. |
| **Freedom Bank** (Freedom SuperApp) | Modern design, deposits and investment products in the same app. | Some features are mainly for investors; deposit and transfer rules are spread across different sections. | Deposits show the expected income before opening and warn clearly that early closing returns the amount without interest. |

## SWOT

| **Strengths** | **Weaknesses** |
|---|---|
| • Transfers cannot be debited twice: each request has a unique reference.<br>• Clear statuses, receipts and an audit log.<br>• Three languages (EN / RU / KK).<br>• Transfers by phone or card show the recipient's name before confirmation.<br>• Automated tests for money logic, security and the interface.<br>• Live online demo on Render that anyone can open. | • Demo only: no real money, no connection to other banks.<br>• Only 14 fictional demo customers.<br>• The free hosting sleeps when idle and resets the database after a restart.<br>• SQLite and a single Python server are not built for many users at the same time.<br>• No mobile app, only a web page. |
| **Opportunities** | **Threats** |
| • Add payments for utilities and mobile operators.<br>• Add notifications (email or SMS) when a transfer completes.<br>• Use the transfer statistics to give saving tips.<br>• Add a second sign-in factor (SMS code) for large transfers. | • Large banks already offer all these features for free.<br>• Security risks: password guessing, stolen sessions.<br>• Rules of the National Bank of Kazakhstan for real payment services.<br>• Users may not trust a new, unknown bank. |
