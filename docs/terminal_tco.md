# Branch Terminal — Total Cost of Ownership (TCO)

Prepared by Kaldybay Khanshaiym (Testing, Analytics & Integration), Team 3.
Prices collected on 2 and 8 December 2026; written supplier quote received on 9 December 2026. All amounts are in KZT, VAT included where the seller shows it.

> All prices come from public listings and official tariff pages in Kazakhstan, with a link and access date for each. Items marked ⚠ are estimates: our own assumptions, or a price for a similar product.

## 1. What we are costing

This is one self-service terminal for a bank branch, as described in the terminal plan (Lab 5–6) and in phase 3 of the rollout plan in the [README](../README.md#businessit-strategy-planning--implementation):

| Component | Why it is needed |
| --- | --- |
| Floor-standing kiosk with touch screen and built-in PC | Runs the internet-banking web app in kiosk mode |
| Encrypted PIN pad (PCI-PTS) | Safe PIN entry for card customers |
| 80 mm receipt printer with auto-cutter | Paper receipt; the digital/printable receipt is Plan B when paper runs out |
| USB fingerprint scanner | Proposed biometric second factor, with PIN as fallback |
| USB whitelisting | Done in the kiosk OS settings; no extra purchase |

We use a **5-year** period: this is a common service life for kiosk hardware and matches the length of a typical service contract.

## 2. Prices and sources

| # | Item | Price used | Source (accessed 2–8 Dec 2026) |
| --- | --- | ---: | --- |
| P1 | Self-service kiosk ЭК-15 (ITB-TRADE, Almaty), includes a card-payment module | 1,308,000 | [satu.kz listing](https://satu.kz/p117286750-terminal-samoobsluzhivaniya.html), [itb-terminal.kz](https://itb-terminal.kz/p117286752-terminal-samoobsluzhivaniya.html) |
| P2 | PIN pad PAX SP20, InfoCart, Almaty (in stock); other Almaty offers from 13,000 | 30,000 ⚠ | [infocart.satu.kz](https://infocart.satu.kz/p1102652-pin-pad-pin.html) |
| P3 | Receipt printer MEGAPOS S80, 80 mm, USB, auto-cutter (other 80 mm models: 22,709–39,000) | 29,990 | [satu.kz, 80 mm printers](https://satu.kz/Chekovyj-printer-80mm.html) |
| P4 | USB fingerprint scanner ZKTeco ZK9500, Pulsar Systems, Almaty (other shops 24,960–36,200) | 26,520 | [pulsar.kz](https://pulsar.kz/p59747948-nastolnyj-usb-schityvatel.html), [tradekz.kz](https://tradekz.kz/p77931854-nastolnyj-schityvatel-otpechatkov.html) |
| R1 | USD/KZT official rate, National Bank of Kazakhstan, 2 Dec 2026 (only to show totals in USD) | 455.58 | [airpress.kz](https://airpress.kz/economics/kurs-valyut-na-2-dekabrya-2026/), [mybuh.kz](https://mybuh.kz/news/kursy-valyut-na-2-dekabrya-2026-g) |
| R2 | Electricity for businesses, Almaty, from 12 Sep 2026, per kWh incl. VAT | 50.03 | [esalmaty.kz business tariffs](https://www.esalmaty.kz/ru/business-tariffs), [duna.kz](https://duna.kz/research/kazakhstan/kommunalnye-tarify-dlya-biznesa-almaty-astana) |
| R3 | Internet: Kazakhtelecom "Internet 100", per month (home tariff, used as a lower bound) | 5,799 ⚠ | [finance.kz](https://finance.kz/internet/kazakhtelekom) |
| R4 | Thermal paper roll, 80 mm | 551 | [satu.kz, 80 mm printers and paper](https://satu.kz/Chekovyj-printer-80mm.html) |
| R5 | IT support technician, Almaty, 1–3 years' experience, per month (net) | 400,000 | [hh.kz vacancies](https://hh.kz/vacancies/inzhener_linux/polnaya_zanyatost) (ARYSTAN IT GROUP); other offers 210,000–650,000 |

**PCI-PTS warning.** The InfoCart listing gives PCI PTS 2.1 for this SP20. Old PTS versions are no longer accepted for new deployments, so for a real rollout we need the SP20 V4 (PCI PTS 4.x) or another PIN pad with a current approval in the [PCI SSC device list](https://www.pcisecuritystandards.org/assessors_and_solutions/pin_transaction_devices). We assume a similar price, so P2 stays marked as an estimate.

## 3. Assumptions

| # | Assumption | Value |
| --- | --- | --- |
| A1 | Installation, delivery and setup (kiosk mode, USB whitelisting, network) | 10% of hardware ⚠ |
| A2 | Kiosk power use while the branch is open | 0.25 kW × 12 h × 365 days = 1,095 kWh per year ⚠ |
| A3 | Paper use; most customers choose the digital receipt | 1 roll per week = 52 rolls per year |
| A4 | Hardware service contract and spare parts | 10% of hardware per year ⚠ |
| A5 | One technician looks after 20 terminals, so each terminal takes 5% of the technician's time | 5% × R5 × 12 |
| A6 | Our own software (the web app) has no licence fee; the kiosk's Windows licence is included in P1 | 0 ⚠ |
| A7 | Prices stay flat for 5 years (no inflation, no tariff growth) | simplification |

## 4. Cost per terminal

**One-time costs (Year 0)**

| Item | KZT |
| --- | ---: |
| Kiosk (P1) | 1,308,000 |
| PIN pad (P2) | 30,000 |
| Receipt printer (P3) | 29,990 |
| Fingerprint scanner (P4) | 26,520 |
| **Hardware total** | **1,394,510** |
| Installation and setup, 10% (A1) | 139,451 |
| **Year 0 total** | **1,533,961** |

**Running costs (per year)**

| Item | Calculation | KZT per year |
| --- | --- | ---: |
| Electricity | 1,095 kWh × 50.03 (A2, R2) | 54,783 |
| Internet | 5,799 × 12 (R3) | 69,588 |
| Thermal paper | 52 × 551 (A3, R4) | 28,652 |
| Service contract and spare parts | 10% × 1,394,510 (A4) | 139,451 |
| Technician time | 5% × 400,000 × 12 (A5, R5) | 240,000 |
| **Total per year** | | **532,474** |

**5-year TCO**

| | Year 0 | Year 1 | Year 2 | Year 3 | Year 4 | Year 5 | **Total** |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| One-time | 1,533,961 | – | – | – | – | – | 1,533,961 |
| Running | – | 532,474 | 532,474 | 532,474 | 532,474 | 532,474 | 2,662,370 |
| **Total** | 1,533,961 | 532,474 | 532,474 | 532,474 | 532,474 | 532,474 | **4,196,331** |

That is about **4.20 million KZT (≈ $9,200)** per terminal over 5 years, or about **69,900 KZT per month**.
The purchase price is only **37%** of the TCO; running costs, mostly technician time and the service contract, are the other **63%**.

For a pilot with **5 branches** (one terminal each): 5 × 4,196,331 = **20,981,655 KZT** over 5 years.

## 5. Sensitivity

| Change | New 5-year TCO per terminal | Difference |
| --- | ---: | ---: |
| Base case | 4,196,331 | – |
| Cheaper wall-mounted kiosk ЭК-16 at 1,140,000 ([satu.kz](https://satu.kz/Terminal-samoobsluzhivaniya.html)) instead of ЭК-15 | 3,927,531 | −6% |
| Kazakhtelecom office package with SIP telephony, 35,200 per month ([kazaktelecom.kz](https://kazaktelecom.kz/office/), dealer page), paid for the terminal alone | 5,960,391 | +42% |
| One technician for 10 terminals instead of 20 | 5,396,331 | +29% |
| No fingerprint scanner (PIN only) | 4,153,899 | −1% |
| Cash-handling terminal from the ITB-TRADE written quote, 2,442,000 (see section 6); it has its own receipt printer, so P3 is not bought | 5,962,747 | +42% |

Staff time and the internet contract change the result much more than the hardware choice, so the number of terminals per technician should be agreed before the rollout.

## 6. Written quote from ITB-TRADE

We asked the kiosk maker ITB-TRADE (Almaty) for a price on the ЭК-15. Their commercial offer, dated 1 December 2026 and received on 9 December 2026, is for a different model: an information terminal that takes and gives out cash.

| Item in the quote | Value |
| --- | --- |
| Terminal: 32" touch screen, PC (G5905, 8 GB RAM, 120 GB SSD), Custom VKP80.2 receipt printer, ITL NV200 bill acceptor with dispenser, SmartHopper coin hopper, ICT SCT 01 coin acceptor | 2,442,000 per unit (the seller does not pay VAT) |
| Payment | 100% in advance |
| Warranty | 12 months from the acceptance act |
| Service | At the seller's office in Almaty |
| Seller's kiosk software (optional) | $3,000 for 15 years plus $100 a year for hosting, or 55,000 per month with support |

How we use it:

- Our terminal is for card customers, so it needs a PIN pad, not cash modules. We keep the listed ЭК-15 with a card-payment module (P1) in the base case and show the quote as a separate scenario in section 5.
- If the bank wants the branch terminal to accept and give out cash, the TCO rises to about **5.96 million KZT** per terminal over 5 years: hardware 2,498,520 (quote + PIN pad + scanner), installation 249,852, running costs 642,875 a year.
- We do not need the seller's software: the terminal runs our own web app (A6). Buying it would add about 1.6 million KZT (option 1, at R1) or 3.3 million KZT (option 2) over 5 years.

## 7. Conclusion

- One terminal costs about 4.2 million KZT over 5 years; a 5-branch pilot costs about 21 million KZT.
- We propose a budget of **4.5 million KZT per terminal over 5 years** (22.5 million KZT for a 5-branch pilot). The estimate of 4.20 million fits it with a reserve of about 304,000 KZT per terminal; a higher price from a supplier quote would show up here first.
- The biometric scanner adds only about 1% to the TCO, so it is worth keeping as a second factor.
- A terminal that also handles cash costs about 5.96 million KZT and does not fit the 4.5 million budget, so cash in and out should stay at the cashier's desk for the pilot.
- The written quote from ITB-TRADE is for the cash model only. Before a real purchase the bank would still need quotes for the exact card model, a PIN pad with a current PCI-PTS approval and business internet, and compare buying with leasing.

## 8. Method

We follow the usual TCO approach: one-time costs (purchase and installation) plus running costs (energy, communication, consumables, maintenance and staff) over the whole service life, with every price linked to a source. Online listings can change, so the access date is shown next to each source.
