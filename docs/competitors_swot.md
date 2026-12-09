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

## What the SWOT tells us (decision)

We do not try to compete with Kaspi.kz or Halyk on the number of features. Our choice is to be **the clearest and safest way to send money**: every transfer is checked before it is sent and is never charged twice.

| Strategy | What we do | Done in the project |
|---|---|---|
| **Use strengths for opportunities (S+O)** | Build on safe transfers and three languages: show the recipient's name, a confirmation step and a clear status for every transfer. | Transfers by phone and card with the recipient's name, confirmation dialog, statuses, receipts, EN / RU / KK. |
| **Use strengths against threats (S+T)** | Answer the security threats with checks on the server, not only in the browser. | Sign-in limit (5 attempts in 15 minutes), limit on recipient checks by phone or card (20 a minute, 100 an hour), suspicious-transfer detector, admin-only routes with `403`, blocking of users. |
| **Fix weaknesses with opportunities (W+O)** | Make the demo easy to try and to trust. | Live demo on Render, 14 demo customers with phones and cards, several weeks of history, admin panel to manage users. |
| **Reduce weaknesses and threats (W+T)** | Be honest about the limits of a demo and plan the next steps. | README states the demo scope; the next steps are a managed database instead of SQLite, a second sign-in factor (SMS code) for large transfers, and checks for the rules of the National Bank of Kazakhstan before any real launch. |

**Final decision:** keep the focus on safe and clear transfers, which the SWOT shows is our main strength and the answer to the biggest threats, and leave payments and a mobile app for after the course.
