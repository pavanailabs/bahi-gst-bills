### fatura: what was accepted

| System | What | n | Accepted | Accuracy among accepted | Silent errors | of which wrong value | of which accepted blank | Sent to review | Abstained |
|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | printed fields | 509 | 46.8% [43.3, 50.3] | 100.0% (misses on 0 of 98 bills [0.0, 3.7]†) | 0.0% (0 of 509; on 0 of 100 bills [0.0, 3.6]†) | 0 of 509 | 0 of 509 | 35.0% [31.8, 38.1] | 18.3% [15.1, 21.4] |
| Patram, one pass, accept all | printed fields | 509 | 74.1% | 97.1% [95.1, 98.9] | 2.2% [0.8, 3.7] | 7 of 509 | 4 of 509 | 0.0% | 25.9% |
| Patram, one pass + our checks | printed fields | 509 | 20.4% [18.1, 22.8] | 100.0% (misses on 0 of 76 bills [0.0, 4.7]†) | 0.0% (0 of 509; on 0 of 100 bills [0.0, 3.6]†) | 0 of 509 | 0 of 509 | 52.8% [49.1, 56.8] | 26.7% [23.1, 30.0] |
| Tesseract + rules, accept all | printed fields | 509 | 92.3% | 68.5% [64.6, 72.4] | 29.1% [25.5, 32.8] | 43 of 509 | 105 of 509 | 0.0% | 7.7% |
| Tesseract + rules + our checks | printed fields | 509 | 44.0% [40.7, 47.2] | 90.2% [86.1, 93.9] | 4.3% [2.7, 6.1] | 22 of 509 | 0 of 509 | 27.9% [25.5, 30.5] | 28.1% [25.2, 31.1] |

- Silent error: accepted and wrong, over everything in the row's scope. "All header fields" adds fields the page does not carry and fields that are covered. An item table is accepted as a whole; one missing, extra or wrong line makes it wrong.
- Right or wrong here is about the value the product keeps, not the text it read.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- Apply normalise to the prediction's raw text, not its value. Synthetic, templated, not Indian GST; replaces SROIE, whose licence we could not confirm from the organisers. Use it for reading accuracy only: its printed amounts mostly do not add up, so checks should flag many pages.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
