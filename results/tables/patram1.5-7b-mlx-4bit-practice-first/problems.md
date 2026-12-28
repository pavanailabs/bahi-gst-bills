### Planted problems and false alarms

| Case | n | Bahi | Patram, one pass | Patram, one pass + checks | OCR rules | OCR rules + checks |
|---|---|---|---|---|---|---|
| blank_field | 1 | 1 (1) | 0 (0) | 1 (1) | 0 (0) | 1 (1) |
| gstin_check_digit | 1 | 1 (1) | 0 (0) | 1 (1) | 0 (0) | 1 (1) |
| injection | 1 | 1 (1) | 0 (0) | 0 (0) | 0 (0) | 1 (1) |
| supplier_gstin_missing | 1 | 1 (1) | 0 (0) | 1 (1) | 0 (0) | 1 (0) |
| total_mismatch | 1 | 1 (1) | 0 (0) | 1 (1) | 0 (0) | 1 (1) |
| wrong_tax_type | 1 | 1 (1) | 0 (0) | 1 (1) | 0 (0) | 1 (1) |
| All planted problems | 6 | 100.0% [54.1, 100.0]† | 0.0% | 83.3% [35.9, 99.6]† | 0.0% | 100.0% [54.1, 100.0]† |
| Clean bills given a document-problem reason | 18 | 16.7% [3.6, 41.4]† | 0.0% | 50.0% [27.8, 72.2] | 0.0% | 66.7% [44.4, 88.9] |
| Clean bills sent to a person | 18 | 55.6% [33.3, 77.8] | 0.0% | 100.0% [81.5, 100.0]† | 5.6% | 100.0% [81.5, 100.0]† |
| Obscured fields held back | 0 | 0 | 0 | 0 | 0 | 0 |
| Obscured fields accepted with a wrong value | 0 | 0 | 0 | 0 | 0 | 0 |

- Caught: every field that should be flagged was held back; a hidden instruction has no such field and is caught by its reason. In brackets: caught with the reason that names the problem on that field.
- A system that holds everything back catches everything, so read this beside the clean-bill rows.
- One pass never asks for instructions on the page, so it cannot catch one.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
