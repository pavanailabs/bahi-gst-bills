### What was accepted, and how often that was wrong

| System | What | n | Accepted | Accuracy among accepted | Silent errors | of which wrong value | of which accepted blank | Sent to review | Abstained |
|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | printed fields | 1479 | 92.8% [90.3, 95.1] | 99.6% (misses on 2 of 120 bills [0.2, 5.9]†) | 0.3% (5 of 1479; on 2 of 120 bills [0.2, 5.9]†) | 1 of 1479 | 4 of 1479 | 7.2% [4.9, 9.7] | 0.0% (0 of 1479; on 0 of 120 bills [0.0, 3.0]†) |
| Bahi (Patram + checks) | all header fields | 1800 | 91.5% [88.6, 94.1] | 99.7% (misses on 2 of 120 bills [0.2, 5.9]†) | 0.3% (5 of 1800; on 2 of 120 bills [0.2, 5.9]†) | 1 of 1800 | 4 of 1800 | 7.2% [4.9, 9.7] | 1.3% [0.4, 2.3] |
| Bahi (Patram + checks) | item tables | 120 | 92.5% [87.5, 96.7] | 98.2% [93.6, 99.8]† | 1.7% [0.2, 5.9]† | 2 of 120 | n/a | 7.5% [3.3, 12.5] | 0.0% [0.0, 3.0]† |
| Patram, one pass, accept all | printed fields | 1479 | 99.5% | 96.4% [95.2, 97.5] | 3.6% [2.5, 4.8] | 48 of 1479 | 5 of 1479 | 0.0% | 0.5% |
| Patram, one pass, accept all | all header fields | 1800 | 98.9% | 96.5% [95.5, 97.5] | 3.4% [2.4, 4.5] | 56 of 1800 | 6 of 1800 | 0.0% | 1.1% |
| Patram, one pass, accept all | item tables | 120 | 100.0% | 90.0% [84.2, 95.0] | 10.0% [5.0, 15.8] | 12 of 120 | n/a | 0.0% | 0.0% |
| Patram, one pass + our checks | printed fields | 1479 | 66.3% [64.1, 68.2] | 100.0% (misses on 0 of 119 bills [0.0, 3.1]†) | 0.0% (0 of 1479; on 0 of 120 bills [0.0, 3.0]†) | 0 of 1479 | 0 of 1479 | 32.8% [30.8, 34.7] | 0.9% (14 of 1479; on 4 of 120 bills [0.9, 8.3]†) |
| Patram, one pass + our checks | all header fields | 1800 | 57.5% [55.0, 59.9] | 99.6% (misses on 4 of 119 bills [0.9, 8.4]†) | 0.2% (4 of 1800; on 4 of 120 bills [0.9, 8.3]†) | 4 of 1800 | 0 of 1800 | 27.7% [26.0, 29.4] | 14.8% [12.6, 17.1] |
| Patram, one pass + our checks | item tables | 120 | 84.2% [77.5, 90.0] | 99.0% [94.6, 100.0]† | 0.8% [0.0, 4.6]† | 1 of 120 | n/a | 15.8% [10.0, 22.5] | 0.0% [0.0, 3.0]† |
| Tesseract + rules, accept all | printed fields | 1479 | 99.5% | 81.3% [76.9, 85.3] | 18.6% [14.6, 23.0] | 178 of 1479 | 97 of 1479 | 0.0% | 0.5% |
| Tesseract + rules, accept all | all header fields | 1800 | 99.6% | 84.2% [80.4, 87.5] | 15.8% [12.4, 19.5] | 183 of 1800 | 101 of 1800 | 0.0% | 0.4% |
| Tesseract + rules, accept all | item tables | 120 | 100.0% | 18.3% [11.7, 25.8] | 81.7% [74.2, 88.3] | 98 of 120 | n/a | 0.0% | 0.0% |
| Tesseract + rules + our checks | printed fields | 1479 | 58.0% [52.6, 63.2] | 98.3% [97.2, 99.2] | 1.0% [0.5, 1.6] | 14 of 1479 | 1 of 1479 | 36.6% [32.4, 41.4] | 5.3% [3.2, 7.8] |
| Tesseract + rules + our checks | all header fields | 1800 | 53.3% [48.3, 58.3] | 98.4% [97.5, 99.2] | 0.8% [0.4, 1.3] | 14 of 1800 | 1 of 1800 | 32.2% [28.3, 36.3] | 14.4% [11.3, 17.6] |
| Tesseract + rules + our checks | item tables | 120 | 43.3% [34.2, 52.5] | 42.3% [28.8, 55.8] | 25.0% [17.5, 32.5] | 30 of 120 | n/a | 56.7% [47.5, 65.8] | 0.0% [0.0, 3.0]† |

- Silent error: accepted and wrong, over everything in the row's scope. "All header fields" adds fields the page does not carry and fields that are covered. An item table is accepted as a whole; one missing, extra or wrong line makes it wrong.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
