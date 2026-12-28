### What was accepted, and how often that was wrong

| System | What | n | Accepted | Accuracy among accepted | Silent errors | of which wrong value | of which accepted blank | Sent to review | Abstained |
|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | printed fields | 1482 | 91.3% [88.8, 93.6] | 100.0% (misses on 0 of 120 bills [0.0, 3.0]†) | 0.0% (0 of 1482; on 0 of 120 bills [0.0, 3.0]†) | 0 of 1482 | 0 of 1482 | 8.7% [6.4, 11.2] | 0.0% (0 of 1482; on 0 of 120 bills [0.0, 3.0]†) |
| Bahi (Patram + checks) | all header fields | 1800 | 90.4% [87.9, 92.8] | 100.0% (misses on 0 of 120 bills [0.0, 3.0]†) | 0.0% (0 of 1800; on 0 of 120 bills [0.0, 3.0]†) | 0 of 1800 | 0 of 1800 | 8.5% [6.2, 11.0] | 1.1% [0.4, 1.9] |
| Bahi (Patram + checks) | item tables | 120 | 92.5% [87.5, 96.7] | 96.4% [91.0, 99.0]† | 3.3% [0.9, 8.3]† | 4 of 120 | n/a | 7.5% [3.3, 12.5] | 0.0% [0.0, 3.0]† |
| Patram, one pass, accept all | printed fields | 1482 | 99.8% | 93.1% [91.3, 94.8] | 6.9% [5.2, 8.7] | 85 of 1482 | 17 of 1482 | 0.0% | 0.2% |
| Patram, one pass, accept all | all header fields | 1800 | 99.6% | 93.4% [91.8, 94.9] | 6.6% [5.1, 8.2] | 100 of 1800 | 18 of 1800 | 0.0% | 0.4% |
| Patram, one pass, accept all | item tables | 120 | 100.0% | 89.2% [83.3, 94.2] | 10.8% [5.8, 16.7] | 13 of 120 | n/a | 0.0% | 0.0% |
| Patram, one pass + our checks | printed fields | 1482 | 62.0% [59.5, 64.3] | 99.6% (misses on 2 of 120 bills [0.2, 5.9]†) | 0.3% (4 of 1482; on 2 of 120 bills [0.2, 5.9]†) | 4 of 1482 | 0 of 1482 | 36.5% [34.5, 38.6] | 1.5% [0.5, 2.7] |
| Patram, one pass + our checks | all header fields | 1800 | 53.5% [50.9, 55.8] | 99.4% (misses on 4 of 120 bills [0.9, 8.3]†) | 0.3% (6 of 1800; on 4 of 120 bills [0.9, 8.3]†) | 6 of 1800 | 0 of 1800 | 31.4% [29.6, 33.5] | 15.1% [13.2, 17.0] |
| Patram, one pass + our checks | item tables | 120 | 84.2% [77.5, 90.0] | 97.0% [91.6, 99.4]† | 2.5% [0.5, 7.1]† | 3 of 120 | n/a | 15.8% [10.0, 22.5] | 0.0% [0.0, 3.0]† |
| Tesseract + rules, accept all | printed fields | 1482 | 99.6% | 83.2% [79.9, 86.6] | 16.7% [13.4, 19.9] | 173 of 1482 | 75 of 1482 | 0.0% | 0.4% |
| Tesseract + rules, accept all | all header fields | 1800 | 99.7% | 86.0% [83.2, 88.7] | 14.0% [11.3, 16.7] | 174 of 1800 | 78 of 1800 | 0.0% | 0.3% |
| Tesseract + rules, accept all | item tables | 120 | 100.0% | 14.2% [8.3, 20.0] | 85.8% [80.0, 91.7] | 103 of 120 | n/a | 0.0% | 0.0% |
| Tesseract + rules + our checks | printed fields | 1482 | 59.4% [54.6, 64.3] | 98.3% [97.4, 99.1] | 1.0% [0.5, 1.6] | 15 of 1482 | 0 of 1482 | 36.4% [32.3, 40.4] | 4.3% [2.7, 6.0] |
| Tesseract + rules + our checks | all header fields | 1800 | 54.4% [49.8, 59.1] | 98.5% [97.6, 99.2] | 0.8% [0.4, 1.3] | 15 of 1800 | 0 of 1800 | 32.1% [28.3, 35.6] | 13.5% [11.1, 16.0] |
| Tesseract + rules + our checks | item tables | 120 | 46.7% [37.5, 55.0] | 28.6% [17.9, 39.3] | 33.3% [25.0, 41.7] | 40 of 120 | n/a | 53.3% [45.0, 62.5] | 0.0% [0.0, 3.0]† |

- Silent error: accepted and wrong, over everything in the row's scope. "All header fields" adds fields the page does not carry and fields that are covered. An item table is accepted as a whole; one missing, extra or wrong line makes it wrong.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
