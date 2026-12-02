# Branch Terminal — Total Cost of Ownership (TCO)

Prepared by Kaldybay Khanshaiym (Testing, Analytics & Integration), Team 48.
Prices collected on 2 December 2026. All amounts are in KZT, VAT included where the seller shows it.

> **Draft.** Items marked ⚠ are assumptions or prices that still need a written quote from a supplier.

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

| # | Item | Price used | Source (accessed 2 Dec 2026) |
| --- | --- | ---: | --- |
| P1 | Self-service kiosk ЭК-15 (ITB-TRADE, Almaty), includes a card-payment module | 1,308,000 | [satu.kz listing](https://satu.kz/p117286750-terminal-samoobsluzhivaniya.html), [itb-terminal.kz](https://itb-terminal.kz/p117286752-terminal-samoobsluzhivaniya.html) |
| P2 | PIN pad PAX SP30: $179–250 in the US, 14,490–16,900 RUB in Russia; we take $250 × 455.58 | 113,900 ⚠ | [allstarterminals.com](https://allstarterminals.com/products/pax-sp30-pin-pad-sp30-00l264-01ea), [pos-center.ru](https://pos-center.ru/pos-periphery/pax-sp30/), USD rate below |
| P3 | Receipt printer MEGAPOS S80, 80 mm, USB, auto-cutter (other 80 mm models: 22,709–39,000) | 29,990 | [satu.kz, 80 mm printers](https://satu.kz/Chekovyj-printer-80mm.html) |
| P4 | USB fingerprint scanner ZKTeco SLK20R: 7,650–12,400 RUB; no KZT price found | 80,000 ⚠ | [saby.ru](https://saby.ru/catalog/X4865823) |
| R1 | USD/KZT official rate, National Bank of Kazakhstan, 2 Dec 2026 | 455.58 | [airpress.kz](https://airpress.kz/economics/kurs-valyut-na-2-dekabrya-2026/), [mybuh.kz](https://mybuh.kz/news/kursy-valyut-na-2-dekabrya-2026-g) |
| R2 | Electricity for businesses, Almaty, from 12 Sep 2026, per kWh incl. VAT | 50.03 | [esalmaty.kz business tariffs](https://www.esalmaty.kz/ru/business-tariffs), [duna.kz](https://duna.kz/research/kazakhstan/kommunalnye-tarify-dlya-biznesa-almaty-astana) |
| R3 | Internet: Kazakhtelecom "Internet 100", per month (home tariff, used as a lower bound) | 5,799 ⚠ | [finance.kz](https://finance.kz/internet/kazakhtelekom) |
| R4 | Thermal paper roll, 80 mm | 551 | [satu.kz, 80 mm printers and paper](https://satu.kz/Chekovyj-printer-80mm.html) |
| R5 | IT support technician, Almaty, 1–3 years' experience, per month (net) | 400,000 | [hh.kz vacancies](https://hh.kz/vacancies/inzhener_linux/polnaya_zanyatost) (ARYSTAN IT GROUP); other offers 210,000–650,000 |

**PCI-PTS warning.** The SP30 datasheet lists it as PCI PTS 3.x. Version 3.x approvals are no longer accepted for new deployments, so for a real rollout we must pick a PIN pad that has a current approval in the [PCI SSC device list](https://www.pcisecuritystandards.org/assessors_and_solutions/pin_transaction_devices). Prices of current models are similar, so we keep P2 as an estimate.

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
| PIN pad (P2) | 113,900 |
| Receipt printer (P3) | 29,990 |
| Fingerprint scanner (P4) | 80,000 |
| **Hardware total** | **1,531,890** |
| Installation and setup, 10% (A1) | 153,189 |
| **Year 0 total** | **1,685,079** |

**Running costs (per year)**

| Item | Calculation | KZT per year |
| --- | --- | ---: |
| Electricity | 1,095 kWh × 50.03 (A2, R2) | 54,783 |
| Internet | 5,799 × 12 (R3) | 69,588 |
| Thermal paper | 52 × 551 (A3, R4) | 28,652 |
| Service contract and spare parts | 10% × 1,531,890 (A4) | 153,189 |
| Technician time | 5% × 400,000 × 12 (A5, R5) | 240,000 |
| **Total per year** | | **546,212** |

**5-year TCO**

| | Year 0 | Year 1 | Year 2 | Year 3 | Year 4 | Year 5 | **Total** |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| One-time | 1,685,079 | – | – | – | – | – | 1,685,079 |
| Running | – | 546,212 | 546,212 | 546,212 | 546,212 | 546,212 | 2,731,060 |
| **Total** | 1,685,079 | 546,212 | 546,212 | 546,212 | 546,212 | 546,212 | **4,416,139** |

That is about **4.42 million KZT (≈ $9,700)** per terminal over 5 years, or about **73,600 KZT per month**.
The purchase price is only **38%** of the TCO; running costs, mostly technician time and the service contract, are the other **62%**.

For a pilot with **5 branches** (one terminal each): 5 × 4,416,139 = **22,080,695 KZT** over 5 years.

## 5. Sensitivity

| Change | New 5-year TCO per terminal | Difference |
| --- | ---: | ---: |
| Base case | 4,416,139 | – |
| Cheaper wall-mounted kiosk ЭК-16 at 1,140,000 ([satu.kz](https://satu.kz/Terminal-samoobsluzhivaniya.html)) instead of ЭК-15 | 4,147,339 | −6% |
| Business internet with SLA costs twice the home tariff | 4,764,079 | +8% |
| One technician for 10 terminals instead of 20 | 5,616,139 | +27% |
| No fingerprint scanner (PIN only) | 4,288,139 | −3% |

Staff time changes the result much more than the hardware choice, so the number of terminals per technician should be agreed before the rollout.

## 6. Conclusion

- One terminal costs about 4.4 million KZT over 5 years; a 5-branch pilot costs about 22 million KZT.
- The budget for phase 3 is: ⚠ **[approved budget — fill in]**. If the budget is at least 4.5 million KZT per terminal, the plan fits with a small reserve.
- The biometric scanner adds only about 3% to the TCO, so it is worth keeping as a second factor.
- Before a real decision, we would ask at least two suppliers for written quotes on the kiosk, a PIN pad with a current PCI-PTS approval and business internet, and compare buying with leasing.

## 7. Method

We follow the usual TCO approach: one-time costs (purchase and installation) plus running costs (energy, communication, consumables, maintenance and staff) over the whole service life, with every price linked to a source. Online listings can change, so the access date is shown next to each source.
