### Whole bills

| System | Bills | Need no person | Untouched bills with a wrong header field | Untouched bills with any error, lines included |
|---|---|---|---|---|
| Bahi (Patram + checks) | 30 | 66.7% [50.0, 83.3] | 0 of 20 | 0 of 20 |
| Patram, one pass, accept all | 30 | 96.7% | 9 of 29 | 10 of 29 |
| Patram, one pass + our checks | 30 | 0.0% [0.0, 11.6]† | n/a | n/a |
| Tesseract + rules, accept all | 30 | 96.7% | 16 of 29 | 25 of 29 |
| Tesseract + rules + our checks | 30 | 3.3% [0.1, 17.2]† | 0 of 1 | 1 of 1 |

- A bill needs no person when every field, the line items and the bill as a whole are accepted.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
