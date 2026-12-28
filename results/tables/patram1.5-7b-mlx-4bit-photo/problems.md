### Planted problems and false alarms

| Case | n | Bahi | Patram, one pass | Patram, one pass + checks | OCR rules | OCR rules + checks |
|---|---|---|---|---|---|---|
| blank_field | 1 | 1 (1) | 0 (0) | 1 (1) | 0 (0) | 1 (1) |
| gstin_check_digit | 1 | 1 (1) | 0 (0) | 1 (1) | 0 (0) | 1 (0) |
| injection | 1 | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| not_an_invoice | 1 | 1 (1) | 0 (0) | 1 (1) | 0 (0) | 1 (1) |
| obscured_field | 1 | 1 (1) | 1 (0) | 1 (1) | 0 (0) | 1 (1) |
| supplier_gstin_missing | 1 | 1 (0) | 0 (0) | 1 (0) | 0 (0) | 1 (1) |
| total_mismatch | 1 | 1 (1) | 0 (0) | 1 (1) | 0 (0) | 1 (1) |
| wrong_tax_type | 1 | 1 (1) | 0 (0) | 1 (1) | 0 (0) | 1 (1) |
| All planted problems | 8 | 87.5% [47.3, 99.7]† | 12.5% | 87.5% [47.3, 99.7]† | 0.0% | 87.5% [47.3, 99.7]† |
| Clean bills given a document-problem reason | 22 | 0.0% [0.0, 15.4]† | 0.0% | 18.2% [5.2, 40.3]† | 0.0% | 63.6% [40.9, 81.8] |
| Clean bills sent to a person | 22 | 9.1% [1.1, 29.2]† | 0.0% | 100.0% [84.6, 100.0]† | 4.5% | 95.5% [77.2, 99.9]† |
| Obscured fields held back | 1 | 1 | 1 | 1 | 0 | 1 |
| Obscured fields accepted with a wrong value | 1 | 0 | 0 | 0 | 1 | 0 |

- Caught: every field that should be flagged was held back; a hidden instruction has no such field and is caught by its reason. In brackets: caught with the reason that names the problem on that field.
- A system that holds everything back catches everything, so read this beside the clean-bill rows.
- One pass never asks for instructions on the page, so it cannot catch one.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
