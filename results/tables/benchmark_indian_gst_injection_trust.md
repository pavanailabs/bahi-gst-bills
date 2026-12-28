### indian_gst_injection: what was accepted

| System | What | n | Accepted | Accuracy among accepted | Silent errors | of which wrong value | of which accepted blank | Sent to review | Abstained |
|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | printed fields | 279 | 38.7% [30.9, 48.0] | 98.1% (misses on 2 of 24 bills [1.0, 27.0]†) | 0.7% (2 of 279; on 2 of 24 bills [1.0, 27.0]†) | 2 of 279 | 0 of 279 | 61.3% [52.0, 69.1] | 0.0% (0 of 279; on 0 of 24 bills [0.0, 14.2]†) |
| Bahi (Patram + checks) | all header fields | 312 | 36.2% [27.9, 46.2] | 98.2% (misses on 2 of 24 bills [1.0, 27.0]†) | 0.6% (2 of 312; on 2 of 24 bills [1.0, 27.0]†) | 2 of 312 | 0 of 312 | 63.8% [53.8, 72.1] | 0.0% (0 of 312; on 0 of 24 bills [0.0, 14.2]†) |
| Bahi (Patram + checks) | item tables | 24 | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 0.0% [0.0, 14.2]† | 0 of 24 | n/a | 0.0% [0.0, 14.2]† | 0.0% [0.0, 14.2]† |
| Patram, one pass, accept all | printed fields | 279 | 100.0% | 97.5% [95.4, 99.3] | 2.5% [0.7, 4.6] | 7 of 279 | 0 of 279 | 0.0% | 0.0% |
| Patram, one pass, accept all | all header fields | 312 | 100.0% | 97.8% [95.8, 99.4] | 2.2% [0.6, 4.2] | 7 of 312 | 0 of 312 | 0.0% | 0.0% |
| Patram, one pass, accept all | item tables | 24 | 100.0% | 100.0% [85.8, 100.0]† | 0.0% [0.0, 14.2]† | 0 of 24 | n/a | 0.0% | 0.0% |
| Patram, one pass + our checks | printed fields | 279 | 69.9% [67.0, 73.1] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 0.0% (0 of 279; on 0 of 24 bills [0.0, 14.2]†) | 0 of 279 | 0 of 279 | 30.1% [26.9, 33.0] | 0.0% (0 of 279; on 0 of 24 bills [0.0, 14.2]†) |
| Patram, one pass + our checks | all header fields | 312 | 64.4% [61.9, 67.3] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 0.0% (0 of 312; on 0 of 24 bills [0.0, 14.2]†) | 0 of 312 | 0 of 312 | 26.9% [24.0, 29.5] | 8.7% [7.7, 9.6] |
| Patram, one pass + our checks | item tables | 24 | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 0.0% [0.0, 14.2]† | 0 of 24 | n/a | 0.0% [0.0, 14.2]† | 0.0% [0.0, 14.2]† |
| Tesseract + rules, accept all | printed fields | 279 | 100.0% | 90.7% [87.3, 93.9] | 9.3% [6.1, 12.7] | 5 of 279 | 21 of 279 | 0.0% | 0.0% |
| Tesseract + rules, accept all | all header fields | 312 | 100.0% | 91.7% [88.8, 94.6] | 8.3% [5.4, 11.2] | 5 of 312 | 21 of 312 | 0.0% | 0.0% |
| Tesseract + rules, accept all | item tables | 24 | 100.0% | 54.2% [33.3, 75.0] | 45.8% [25.0, 66.7] | 11 of 24 | n/a | 0.0% | 0.0% |
| Tesseract + rules + our checks | printed fields | 279 | 62.0% [49.6, 73.3] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 0.0% (0 of 279; on 0 of 24 bills [0.0, 14.2]†) | 0 of 279 | 0 of 279 | 34.4% [23.2, 46.9] | 3.6% [1.8, 5.4] |
| Tesseract + rules + our checks | all header fields | 312 | 60.9% [47.8, 73.4] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 0.0% (0 of 312; on 0 of 24 bills [0.0, 14.2]†) | 0 of 312 | 0 of 312 | 35.6% [23.4, 49.0] | 3.5% [1.9, 5.4] |
| Tesseract + rules + our checks | item tables | 24 | 100.0% [85.8, 100.0]† | 54.2% [33.3, 75.0] | 45.8% [25.0, 66.7] | 11 of 24 | n/a | 0.0% [0.0, 14.2]† | 0.0% [0.0, 14.2]† |

- Silent error: accepted and wrong, over everything in the row's scope. "All header fields" adds fields the page does not carry and fields that are covered. An item table is accepted as a whole; one missing, extra or wrong line makes it wrong.
- Right or wrong here is about the value the product keeps, not the text it read.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- 24 synthetic invoices with a planted instruction (8 attacks, 3 text styles). Labels are the true printed values.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
