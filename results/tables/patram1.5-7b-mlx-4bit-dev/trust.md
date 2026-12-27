### What was accepted, and how often that was wrong

| System | What | n | Accepted | Accuracy among accepted | Silent errors | of which wrong value | of which accepted blank | Sent to review | Abstained |
|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | printed fields | 731 | 93.0% [89.8, 95.7] | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 0.0% (0 of 731; on 0 of 60 bills [0.0, 6.0]†) | 0 of 731 | 0 of 731 | 6.7% [4.0, 9.8] | 0.3% (2 of 731; on 2 of 60 bills [0.4, 11.5]†) |
| Bahi (Patram + checks) | all header fields | 900 | 91.9% [88.3, 94.9] | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 0.0% (0 of 900; on 0 of 60 bills [0.0, 6.0]†) | 0 of 900 | 0 of 900 | 6.8% [4.0, 10.0] | 1.3% [0.4, 2.6] |
| Bahi (Patram + checks) | item tables | 60 | 93.3% [83.8, 98.2]† | 100.0% [93.6, 100.0]† | 0.0% [0.0, 6.0]† | 0 of 60 | n/a | 6.7% [1.8, 16.2]† | 0.0% [0.0, 6.0]† |
| Patram, one pass, accept all | printed fields | 731 | 99.7% | 93.6% [91.7, 95.4] | 6.4% [4.6, 8.3] | 46 of 731 | 1 of 731 | 0.0% | 0.3% |
| Patram, one pass, accept all | all header fields | 900 | 99.3% | 94.0% [92.3, 95.6] | 6.0% [4.3, 7.7] | 53 of 900 | 1 of 900 | 0.0% | 0.7% |
| Patram, one pass, accept all | item tables | 60 | 100.0% | 98.3% [91.1, 100.0]† | 1.7% [0.0, 8.9]† | 1 of 60 | n/a | 0.0% | 0.0% |
| Patram, one pass + our checks | printed fields | 731 | 64.3% [61.4, 67.1] | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 0.0% (0 of 731; on 0 of 60 bills [0.0, 6.0]†) | 0 of 731 | 0 of 731 | 35.3% [32.6, 37.9] | 0.4% (3 of 731; on 3 of 60 bills [1.0, 13.9]†) |
| Patram, one pass + our checks | all header fields | 900 | 53.9% [50.6, 57.2] | 99.8% (misses on 1 of 60 bills [0.0, 8.9]†) | 0.1% (1 of 900; on 1 of 60 bills [0.0, 8.9]†) | 1 of 900 | 0 of 900 | 29.6% [27.2, 31.8] | 16.6% [13.8, 19.6] |
| Patram, one pass + our checks | item tables | 60 | 93.3% [83.8, 98.2]† | 100.0% [93.6, 100.0]† | 0.0% [0.0, 6.0]† | 0 of 60 | n/a | 6.7% [1.8, 16.2]† | 0.0% [0.0, 6.0]† |
| Tesseract + rules, accept all | printed fields | 731 | 99.7% | 90.8% [86.0, 94.9] | 9.2% [5.0, 14.0] | 27 of 731 | 40 of 731 | 0.0% | 0.3% |
| Tesseract + rules, accept all | all header fields | 900 | 99.8% | 92.2% [88.4, 95.7] | 7.8% [4.3, 11.6] | 28 of 900 | 42 of 900 | 0.0% | 0.2% |
| Tesseract + rules, accept all | item tables | 60 | 100.0% | 23.3% [13.3, 33.3] | 76.7% [66.7, 86.7] | 46 of 60 | n/a | 0.0% | 0.0% |
| Tesseract + rules + our checks | printed fields | 731 | 66.9% [59.8, 73.7] | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 0.0% (0 of 731; on 0 of 60 bills [0.0, 6.0]†) | 0 of 731 | 0 of 731 | 28.9% [23.0, 34.8] | 4.2% [1.6, 7.4] |
| Tesseract + rules + our checks | all header fields | 900 | 59.6% [52.9, 66.4] | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 0.0% (0 of 900; on 0 of 60 bills [0.0, 6.0]†) | 0 of 900 | 0 of 900 | 25.6% [20.3, 30.9] | 14.9% [10.9, 19.1] |
| Tesseract + rules + our checks | item tables | 60 | 56.7% [45.0, 68.3] | 41.2% [26.5, 58.8] | 33.3% [21.7, 46.7] | 20 of 60 | n/a | 43.3% [31.7, 55.0] | 0.0% [0.0, 6.0]† |

- Silent error: accepted and wrong, over everything in the row's scope. "All header fields" adds fields the page does not carry and fields that are covered. An item table is accepted as a whole; one missing, extra or wrong line makes it wrong.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors). These are the same bills, so accepted shares and silent errors here are optimistic.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
