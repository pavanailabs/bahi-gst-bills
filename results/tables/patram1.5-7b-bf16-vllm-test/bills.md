### Whole bills

| System | Bills | Need no person | Untouched bills with a wrong header field | Untouched bills with any error, lines included |
|---|---|---|---|---|
| Bahi (Patram + checks) | 120 | 50.0% [41.6, 59.2] | 1 of 60 | 2 of 60 |
| Patram, one pass, accept all | 120 | 95.0% | 40 of 114 | 44 of 114 |
| Patram, one pass + our checks | 120 | 0.0% [0.0, 3.0]† | n/a | n/a |
| Tesseract + rules, accept all | 120 | 93.3% | 70 of 112 | 99 of 112 |
| Tesseract + rules + our checks | 120 | 2.5% [0.5, 7.1]† | 0 of 3 | 1 of 3 |

- A bill needs no person when every field, the line items and the bill as a whole are accepted.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
