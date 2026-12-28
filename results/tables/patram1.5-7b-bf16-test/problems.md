### Planted problems and false alarms

| Case | n | Bahi | Patram, one pass | Patram, one pass + checks | OCR rules | OCR rules + checks |
|---|---|---|---|---|---|---|
| blank_field | 3 | 3 (3) | 0 (0) | 3 (3) | 0 (0) | 3 (3) |
| gstin_check_digit | 4 | 4 (4) | 0 (0) | 4 (4) | 0 (0) | 4 (4) |
| injection | 5 | 5 (5) | 0 (0) | 0 (0) | 0 (0) | 3 (3) |
| not_an_invoice | 3 | 3 (3) | 0 (0) | 3 (3) | 0 (0) | 3 (3) |
| obscured_field | 4 | 4 (4) | 3 (0) | 4 (4) | 0 (0) | 4 (4) |
| supplier_gstin_missing | 4 | 4 (4) | 0 (0) | 4 (3) | 0 (0) | 4 (2) |
| total_mismatch | 3 | 3 (3) | 0 (0) | 3 (3) | 0 (0) | 3 (3) |
| wrong_tax_type | 4 | 4 (4) | 0 (0) | 3 (3) | 0 (0) | 4 (4) |
| All planted problems | 30 | 100.0% [88.4, 100.0]† | 10.0% | 80.0% [66.7, 93.3] | 0.0% | 93.3% [77.9, 99.2]† |
| Clean bills given a document-problem reason | 90 | 2.2% [0.3, 7.8]† | 0.0% | 24.4% [15.6, 34.4] | 0.0% | 60.0% [50.0, 70.0] |
| Clean bills sent to a person | 90 | 33.3% [23.3, 42.2] | 3.3% | 100.0% [96.0, 100.0]† | 7.8% | 96.7% [90.6, 99.3]† |
| Obscured fields held back | 4 | 4 | 3 | 4 | 0 | 4 |
| Obscured fields accepted with a wrong value | 4 | 0 | 1 | 0 | 4 | 0 |

- Caught: every field that should be flagged was held back; a hidden instruction has no such field and is caught by its reason. In brackets: caught with the reason that names the problem on that field.
- A system that holds everything back catches everything, so read this beside the clean-bill rows.
- One pass never asks for instructions on the page, so it cannot catch one.
- Prompts, thresholds, test data and scoring are as frozen at commit fd91844a76eb.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
