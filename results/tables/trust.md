### What was accepted, and how often that was wrong

| System | What | n | Accepted | Accuracy among accepted | Silent errors | of which wrong value | of which accepted blank | Sent to review | Abstained |
|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | printed fields | 1479 | 91.8% [89.0, 94.1] | 99.0% (misses on 3 of 120 bills [0.5, 7.1]†) | 0.9% (13 of 1479; on 3 of 120 bills [0.5, 7.1]†) | 1 of 1479 | 12 of 1479 | 8.2% [5.9, 10.9] | 0.1% (1 of 1479; on 1 of 120 bills [0.0, 4.6]†) |
| Bahi (Patram + checks) | all header fields | 1800 | 90.9% [88.2, 93.3] | 99.2% (misses on 3 of 120 bills [0.5, 7.1]†) | 0.7% (13 of 1800; on 3 of 120 bills [0.5, 7.1]†) | 1 of 1800 | 12 of 1800 | 8.1% [5.8, 10.8] | 0.9% [0.4, 1.6] |
| Bahi (Patram + checks) | item tables | 120 | 92.5% [87.5, 96.7] | 97.3% [92.3, 99.4]† | 2.5% [0.5, 7.1]† | 3 of 120 | n/a | 7.5% [3.3, 12.5] | 0.0% [0.0, 3.0]† |
| Patram, one pass, accept all | printed fields | 1479 | 100.0% | 93.8% [92.1, 95.3] | 6.2% [4.7, 7.9] | 77 of 1479 | 14 of 1479 | 0.0% | 0.0% |
| Patram, one pass, accept all | all header fields | 1800 | 99.9% | 94.1% [92.6, 95.4] | 5.9% [4.6, 7.4] | 90 of 1800 | 16 of 1800 | 0.0% | 0.1% |
| Patram, one pass, accept all | item tables | 120 | 100.0% | 95.0% [90.8, 98.3] | 5.0% [1.7, 9.2] | 6 of 120 | n/a | 0.0% | 0.0% |
| Patram, one pass + our checks | printed fields | 1479 | 62.7% [60.4, 65.0] | 99.7% (misses on 3 of 120 bills [0.5, 7.1]†) | 0.2% (3 of 1479; on 3 of 120 bills [0.5, 7.1]†) | 3 of 1479 | 0 of 1479 | 36.2% [34.0, 38.5] | 1.1% [0.1, 2.3] |
| Patram, one pass + our checks | all header fields | 1800 | 54.3% [51.8, 56.8] | 99.4% [98.9, 99.8] | 0.3% [0.1, 0.6] | 6 of 1800 | 0 of 1800 | 30.9% [28.9, 32.9] | 14.8% [12.8, 16.8] |
| Patram, one pass + our checks | item tables | 120 | 88.3% [82.5, 94.2] | 98.1% [93.4, 99.8]† | 1.7% [0.2, 5.9]† | 2 of 120 | n/a | 11.7% [5.8, 17.5] | 0.0% [0.0, 3.0]† |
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
