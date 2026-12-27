### Whole bills

| System | Bills | Need no person | Untouched bills with a wrong header field | Untouched bills with any error, lines included |
|---|---|---|---|---|
| Bahi (Patram + checks) | 60 | 51.7% [40.0, 65.0] | 0 of 31 | 0 of 31 |
| Patram, one pass, accept all | 60 | 95.0% | 32 of 57 | 32 of 57 |
| Patram, one pass + our checks | 60 | 0.0% [0.0, 6.0]† | n/a | n/a |
| Tesseract + rules, accept all | 60 | 98.3% | 22 of 59 | 47 of 59 |
| Tesseract + rules + our checks | 60 | 5.0% [1.0, 13.9]† | 0 of 3 | 2 of 3 |

- A bill needs no person when every field, the line items and the bill as a whole are accepted.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
