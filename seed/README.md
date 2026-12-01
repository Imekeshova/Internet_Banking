# Demo data

The server loads this data only into an empty database. All people, phone numbers and card numbers are fictional; every card number fails the Luhn check.

Password for every demo user: `DemoPass!23`. Aruzhan is the administrator.

| Customer | Email | Phone | Account | Card |
| --- | --- | --- | --- | --- |
| Aruzhan S. | `aruzhan@example.test` | +7 701 100 10 42 | Everyday account | 4400 4300 1042 1042 |
| Dias T. | `dias@example.test` | +7 701 200 88 21 | Everyday account | 4400 4300 8821 8821 |
| Amina K. | `amina@example.test` | +7 701 300 33 07 | Savings account | 4400 4300 3307 3307 |
| Nurlan B. | `nurlan@example.test` | +7 702 400 44 15 | Everyday account | 4400 0100 4415 4415 |
| Timur A. | `timur@example.test` | +7 705 500 55 26 | Everyday account | 4400 0000 5526 5526 |
| Timur A. | `timur@example.test` | +7 705 500 55 26 | Savings account | 4400 0100 5599 5599 |
| Zhanar M. | `zhanar@example.test` | +7 707 600 66 37 | Everyday account | 4400 0000 6637 6637 |
| Zhanar M. | `zhanar@example.test` | +7 707 600 66 37 | Savings account | 4400 0000 6699 6699 |
| Yerlan O. | `yerlan@example.test` | +7 708 700 77 48 | Everyday account | 4400 0000 7748 7748 |
| Saule N. | `saule@example.test` | +7 747 800 88 59 | Everyday account | 4400 0000 8859 8859 |
| Bekzat D. | `bekzat@example.test` | +7 771 900 99 60 | Everyday account | 4400 0000 9960 9960 |
| Madina R. | `madina@example.test` | +7 775 010 10 71 | Everyday account | 4400 0000 1071 1071 |
| Alikhan E. | `alikhan@example.test` | +7 776 111 21 82 | Everyday account | 4400 0100 2182 2182 |
| Dana Zh. | `dana@example.test` | +7 777 212 32 93 | Everyday account | 4400 0000 3293 3293 |
| Ruslan I. | `ruslan@example.test` | +7 778 313 43 04 | Everyday account | 4400 0000 4304 4304 |
| Kamila U. | `kamila@example.test` | +7 700 414 54 15 | Everyday account | 4400 0000 5415 5415 |

To load it again, stop the server, move or remove `banking.sqlite3` and start the server. Or set `BANK_DB` to a new file name.
