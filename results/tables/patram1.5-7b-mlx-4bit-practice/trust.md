### What was accepted, and how often that was wrong

| System | What | n | Accepted | Accuracy among accepted | Silent errors | of which wrong value | of which accepted blank | Sent to review | Abstained |
|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | printed fields | 307 | 91.5% [85.6, 95.8] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 0.0% (0 of 307; on 0 of 24 bills [0.0, 14.2]†) | 0 of 307 | 0 of 307 | 8.1% [4.0, 13.9] | 0.3% (1 of 307; on 1 of 24 bills [0.1, 21.1]†) |
| Bahi (Patram + checks) | all header fields | 360 | 91.4% [85.6, 95.8] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 0.0% (0 of 360; on 0 of 24 bills [0.0, 14.2]†) | 0 of 360 | 0 of 360 | 8.3% [4.2, 13.9] | 0.3% (1 of 360; on 1 of 24 bills [0.1, 21.1]†) |
| Bahi (Patram + checks) | item tables | 24 | 75.0% [58.3, 91.7] | 100.0% [81.5, 100.0]† | 0.0% [0.0, 14.2]† | 0 of 24 | n/a | 25.0% [8.3, 41.7] | 0.0% [0.0, 14.2]† |
| Patram, one pass, accept all | printed fields | 307 | 99.7% | 91.2% [85.5, 95.1] | 8.8% [4.9, 14.3] | 17 of 307 | 10 of 307 | 0.0% | 0.3% |
| Patram, one pass, accept all | all header fields | 360 | 99.7% | 91.4% [87.1, 94.4] | 8.6% [5.6, 12.8] | 21 of 360 | 10 of 360 | 0.0% | 0.3% |
| Patram, one pass, accept all | item tables | 24 | 100.0% | 79.2% [62.5, 91.7] | 20.8% [8.3, 37.5] | 5 of 24 | n/a | 0.0% | 0.0% |
| Patram, one pass + our checks | printed fields | 307 | 58.0% [52.1, 62.9] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 0.0% (0 of 307; on 0 of 24 bills [0.0, 14.2]†) | 0 of 307 | 0 of 307 | 38.4% [33.8, 43.2] | 3.6% (11 of 307; on 2 of 24 bills [1.0, 27.0]†) |
| Patram, one pass + our checks | all header fields | 360 | 51.1% [44.4, 56.7] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 0.0% (0 of 360; on 0 of 24 bills [0.0, 14.2]†) | 0 of 360 | 0 of 360 | 33.9% [29.7, 38.1] | 15.0% [9.7, 22.5] |
| Patram, one pass + our checks | item tables | 24 | 75.0% [58.3, 91.7] | 100.0% [81.5, 100.0]† | 0.0% [0.0, 14.2]† | 0 of 24 | n/a | 25.0% [8.3, 41.7] | 0.0% [0.0, 14.2]† |
| Tesseract + rules, accept all | printed fields | 307 | 99.7% | 85.6% [77.2, 92.4] | 14.3% [7.6, 22.6] | 26 of 307 | 18 of 307 | 0.0% | 0.3% |
| Tesseract + rules, accept all | all header fields | 360 | 99.7% | 87.5% [80.2, 93.3] | 12.5% [6.7, 19.7] | 27 of 360 | 18 of 360 | 0.0% | 0.3% |
| Tesseract + rules, accept all | item tables | 24 | 100.0% | 12.5% [2.7, 32.4]† | 87.5% [67.6, 97.3]† | 21 of 24 | n/a | 0.0% | 0.0% |
| Tesseract + rules + our checks | printed fields | 307 | 55.4% [44.2, 66.1] | 100.0% (misses on 0 of 23 bills [0.0, 14.8]†) | 0.0% (0 of 307; on 0 of 24 bills [0.0, 14.2]†) | 0 of 307 | 0 of 307 | 39.4% [30.2, 49.0] | 5.2% [1.3, 10.8] |
| Tesseract + rules + our checks | all header fields | 360 | 52.8% [42.2, 62.8] | 100.0% (misses on 0 of 23 bills [0.0, 14.8]†) | 0.0% (0 of 360; on 0 of 24 bills [0.0, 14.2]†) | 0 of 360 | 0 of 360 | 36.1% [27.2, 45.3] | 11.1% [6.1, 17.5] |
| Tesseract + rules + our checks | item tables | 24 | 45.8% [29.2, 62.5] | 18.2% [2.3, 51.8]† | 37.5% [20.8, 54.2] | 9 of 24 | n/a | 54.2% [37.5, 70.8] | 0.0% [0.0, 14.2]† |

- Silent error: accepted and wrong, over everything in the row's scope. "All header fields" adds fields the page does not carry and fields that are covered. An item table is accepted as a whole; one missing, extra or wrong line makes it wrong.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
