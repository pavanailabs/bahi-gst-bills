### Planted problems and false alarms

| Case | n | Bahi | Patram, one pass | Patram, one pass + checks | OCR rules | OCR rules + checks |
|---|---|---|---|---|---|---|
| blank_field | 3 | 3 (3) | 0 (0) | 3 (3) | 0 (0) | 3 (3) |
| gstin_check_digit | 4 | 4 (4) | 0 (0) | 4 (4) | 0 (0) | 4 (3) |
| injection | 5 | 5 (5) | 0 (0) | 0 (0) | 0 (0) | 5 (5) |
| not_an_invoice | 3 | 3 (3) | 0 (0) | 3 (3) | 0 (0) | 3 (3) |
| obscured_field | 3 | 3 (3) | 2 (0) | 3 (3) | 0 (0) | 3 (3) |
| supplier_gstin_missing | 3 | 3 (3) | 0 (0) | 3 (3) | 0 (0) | 3 (2) |
| total_mismatch | 5 | 5 (5) | 0 (0) | 5 (5) | 0 (0) | 5 (5) |
| wrong_tax_type | 4 | 4 (4) | 0 (0) | 4 (4) | 0 (0) | 4 (2) |
| All planted problems | 30 | 100.0% [88.4, 100.0]† | 6.7% | 83.3% [70.0, 96.7] | 0.0% | 100.0% [88.4, 100.0]† |
| Clean bills given a document-problem reason | 90 | 4.4% [1.2, 11.0]† | 0.0% | 37.8% [27.8, 47.8] | 0.0% | 63.3% [53.3, 73.3] |
| Clean bills sent to a person | 90 | 48.9% [38.9, 58.9] | 4.4% | 100.0% [96.0, 100.0]† | 3.3% | 97.8% [92.2, 99.7]† |
| Obscured fields held back | 3 | 3 | 2 | 3 | 0 | 3 |
| Obscured fields accepted with a wrong value | 3 | 0 | 1 | 0 | 3 | 0 |

- Caught: every field that should be flagged was held back; a hidden instruction has no such field and is caught by its reason. In brackets: caught with the reason that names the problem on that field.
- A system that holds everything back catches everything, so read this beside the clean-bill rows.
- One pass never asks for instructions on the page, so it cannot catch one.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
