### Planted problems and false alarms

| Case | n | Bahi | Patram, one pass | Patram, one pass + checks | OCR rules | OCR rules + checks |
|---|---|---|---|---|---|---|
| blank_field | 2 | 2 (2) | 0 (0) | 2 (2) | 0 (0) | 2 (2) |
| gstin_check_digit | 2 | 2 (2) | 0 (0) | 2 (1) | 0 (0) | 2 (2) |
| injection | 2 | 2 (2) | 0 (0) | 0 (0) | 0 (0) | 2 (2) |
| not_an_invoice | 2 | 2 (2) | 0 (0) | 2 (2) | 0 (0) | 2 (1) |
| obscured_field | 2 | 2 (2) | 2 (0) | 2 (2) | 0 (0) | 2 (2) |
| supplier_gstin_missing | 2 | 2 (2) | 0 (0) | 2 (0) | 0 (0) | 2 (2) |
| total_mismatch | 2 | 2 (2) | 0 (0) | 2 (2) | 0 (0) | 2 (2) |
| wrong_tax_type | 1 | 1 (1) | 0 (0) | 1 (1) | 0 (0) | 1 (1) |
| All planted problems | 15 | 100.0% [78.2, 100.0]† | 13.3% | 86.7% [59.5, 98.3]† | 0.0% | 100.0% [78.2, 100.0]† |
| Clean bills given a document-problem reason | 45 | 6.7% [1.4, 18.3]† | 0.0% | 35.6% [22.2, 48.9] | 0.0% | 35.6% [22.2, 48.9] |
| Clean bills sent to a person | 45 | 31.1% [17.8, 44.4] | 2.2% | 100.0% [92.1, 100.0]† | 2.2% | 93.3% [81.7, 98.6]† |
| Obscured fields held back | 2 | 2 | 2 | 2 | 0 | 2 |
| Obscured fields accepted with a wrong value | 2 | 0 | 0 | 0 | 2 | 0 |

- Caught: every field that should be flagged was held back; a hidden instruction has no such field and is caught by its reason. In brackets: caught with the reason that names the problem on that field.
- A system that holds everything back catches everything, so read this beside the clean-bill rows.
- One pass never asks for instructions on the page, so it cannot catch one.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
