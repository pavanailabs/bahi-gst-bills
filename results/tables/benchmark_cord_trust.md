### cord: what was accepted

| System | What | n | Accepted | Accuracy among accepted | Silent errors | of which wrong value | of which accepted blank | Sent to review | Abstained |
|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | printed fields | 116 | 76.7% [68.7, 84.5] | 71.9% [61.3, 81.7] | 21.6% [13.8, 29.7] | 25 of 116 | 0 of 116 | 21.6% [13.7, 29.7] | 1.7% (2 of 116; on 2 of 95 bills [0.3, 7.4]†) |
| Bahi (Patram + checks) | item tables | 100 | 61.0% [51.0, 70.0] | 29.5% [18.0, 41.0] | 43.0% [34.0, 52.0] | 43 of 100 | n/a | 39.0% [30.0, 49.0] | 0.0% [0.0, 3.6]† |
| Patram, one pass, accept all | printed fields | 116 | 93.1% | 64.8% [54.7, 74.5] | 32.8% [23.7, 42.1] | 37 of 116 | 1 of 116 | 0.0% | 6.9% |
| Patram, one pass, accept all | item tables | 100 | 100.0% | 14.0% [8.0, 21.0] | 86.0% [79.0, 92.0] | 86 of 100 | n/a | 0.0% | 0.0% |
| Patram, one pass + our checks | printed fields | 116 | 0.0% (0 of 116; on 0 of 95 bills [0.0, 3.8]†) | n/a | 0.0% (0 of 116; on 0 of 95 bills [0.0, 3.8]†) | 0 of 116 | 0 of 116 | 92.2% [86.4, 96.8] | 7.8% [3.2, 13.6] |
| Patram, one pass + our checks | item tables | 100 | 33.0% [24.0, 42.0] | 30.3% [15.2, 45.5] | 23.0% [15.0, 31.0] | 23 of 100 | n/a | 67.0% [58.0, 76.0] | 0.0% [0.0, 3.6]† |
| Tesseract + rules, accept all | printed fields | 116 | 100.0% | 19.0% [12.4, 26.3] | 81.0% [73.7, 87.6] | 45 of 116 | 49 of 116 | 0.0% | 0.0% |
| Tesseract + rules, accept all | item tables | 100 | 100.0% | 6.0% [2.0, 11.0] | 94.0% [89.0, 98.0] | 94 of 100 | n/a | 0.0% | 0.0% |
| Tesseract + rules + our checks | printed fields | 116 | 13.8% [8.0, 20.5] | 75.0% [47.6, 92.7]† | 3.4% (4 of 116; on 4 of 95 bills [1.2, 10.4]†) | 4 of 116 | 0 of 116 | 44.0% [35.0, 52.6] | 42.2% [33.0, 51.7] |
| Tesseract + rules + our checks | item tables | 100 | 14.0% [8.0, 21.0] | 35.7% [14.3, 57.1] | 9.0% [4.0, 15.0] | 9 of 100 | n/a | 86.0% [79.0, 92.0] | 0.0% [0.0, 3.6]† |

- Silent error: accepted and wrong, over everything in the row's scope. "All header fields" adds fields the page does not carry and fields that are covered. An item table is accepted as a whole; one missing, extra or wrong line makes it wrong.
- Right or wrong here is about the value the product keeps, not the text it read.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- Apply normalise to the prediction's raw text, not its value: the Indian normaliser reads '50.000' as 50. A line's taxable_amount is the printed line price, which may include tax.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
