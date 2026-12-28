### What was accepted, and how often that was wrong

| System | What | n | Accepted | Accuracy among accepted | Silent errors | of which wrong value | of which accepted blank | Sent to review | Abstained |
|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | printed fields | 361 | 95.8% [92.7, 98.3] | 100.0% (misses on 0 of 30 bills [0.0, 11.6]†) | 0.0% (0 of 361; on 0 of 30 bills [0.0, 11.6]†) | 0 of 361 | 0 of 361 | 4.2% [1.7, 7.3] | 0.0% (0 of 361; on 0 of 30 bills [0.0, 11.6]†) |
| Bahi (Patram + checks) | all header fields | 450 | 95.1% [91.8, 97.8] | 100.0% (misses on 0 of 30 bills [0.0, 11.6]†) | 0.0% (0 of 450; on 0 of 30 bills [0.0, 11.6]†) | 0 of 450 | 0 of 450 | 4.4% [2.0, 7.6] | 0.4% (2 of 450; on 2 of 30 bills [0.8, 22.1]†) |
| Bahi (Patram + checks) | item tables | 30 | 93.3% [77.9, 99.2]† | 96.4% [81.7, 99.9]† | 3.3% [0.1, 17.2]† | 1 of 30 | n/a | 6.7% [0.8, 22.1]† | 0.0% [0.0, 11.6]† |
| Patram, one pass, accept all | printed fields | 361 | 100.0% | 97.5% [96.1, 98.9] | 2.5% [1.1, 3.9] | 8 of 361 | 1 of 361 | 0.0% | 0.0% |
| Patram, one pass, accept all | all header fields | 450 | 99.8% | 97.6% [96.2, 98.9] | 2.4% [1.1, 3.8] | 10 of 450 | 1 of 450 | 0.0% | 0.2% |
| Patram, one pass, accept all | item tables | 30 | 100.0% | 96.7% [82.8, 99.9]† | 3.3% [0.1, 17.2]† | 1 of 30 | n/a | 0.0% | 0.0% |
| Patram, one pass + our checks | printed fields | 361 | 67.6% [63.6, 70.9] | 100.0% (misses on 0 of 30 bills [0.0, 11.6]†) | 0.0% (0 of 361; on 0 of 30 bills [0.0, 11.6]†) | 0 of 361 | 0 of 361 | 32.1% [28.9, 36.1] | 0.3% (1 of 361; on 1 of 30 bills [0.1, 17.2]†) |
| Patram, one pass + our checks | all header fields | 450 | 58.4% [53.8, 62.4] | 99.6% (misses on 1 of 30 bills [0.1, 17.2]†) | 0.2% (1 of 450; on 1 of 30 bills [0.1, 17.2]†) | 1 of 450 | 0 of 450 | 26.7% [23.8, 30.0] | 14.9% [11.8, 18.7] |
| Patram, one pass + our checks | item tables | 30 | 93.3% [77.9, 99.2]† | 96.4% [81.7, 99.9]† | 3.3% [0.1, 17.2]† | 1 of 30 | n/a | 6.7% [0.8, 22.1]† | 0.0% [0.0, 11.6]† |
| Tesseract + rules, accept all | printed fields | 361 | 99.7% | 89.4% [84.4, 94.2] | 10.5% [5.8, 15.5] | 28 of 361 | 10 of 361 | 0.0% | 0.3% |
| Tesseract + rules, accept all | all header fields | 450 | 99.8% | 91.1% [87.3, 94.7] | 8.9% [5.3, 12.7] | 29 of 450 | 11 of 450 | 0.0% | 0.2% |
| Tesseract + rules, accept all | item tables | 30 | 100.0% | 26.7% [10.0, 43.3] | 73.3% [56.7, 90.0] | 22 of 30 | n/a | 0.0% | 0.0% |
| Tesseract + rules + our checks | printed fields | 361 | 79.2% [73.1, 84.7] | 97.2% (misses on 4 of 30 bills [3.8, 30.7]†) | 2.2% (8 of 361; on 4 of 30 bills [3.8, 30.7]†) | 8 of 361 | 0 of 361 | 18.6% [13.5, 24.1] | 2.2% [0.8, 3.9] |
| Tesseract + rules + our checks | all header fields | 450 | 70.2% [62.7, 77.6] | 97.5% (misses on 4 of 30 bills [3.8, 30.7]†) | 1.8% (8 of 450; on 4 of 30 bills [3.8, 30.7]†) | 8 of 450 | 0 of 450 | 17.1% [12.7, 22.0] | 12.7% [8.0, 18.0] |
| Tesseract + rules + our checks | item tables | 30 | 66.7% [50.0, 83.3] | 40.0% [20.0, 60.0] | 40.0% [23.3, 56.7] | 12 of 30 | n/a | 33.3% [16.7, 50.0] | 0.0% [0.0, 11.6]† |

- Silent error: accepted and wrong, over everything in the row's scope. "All header fields" adds fields the page does not carry and fields that are covered. An item table is accepted as a whole; one missing, extra or wrong line makes it wrong.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
