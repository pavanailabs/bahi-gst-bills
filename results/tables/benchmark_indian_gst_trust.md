### indian_gst: what was accepted

| System | What | n | Accepted | Accuracy among accepted | Silent errors | of which wrong value | of which accepted blank | Sent to review | Abstained |
|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | printed fields | 1163 | 95.0% [92.9, 96.7] | 99.7% (misses on 3 of 100 bills [0.6, 8.5]†) | 0.3% (3 of 1163; on 3 of 100 bills [0.6, 8.5]†) | 3 of 1163 | 0 of 1163 | 5.0% [3.3, 7.1] | 0.0% (0 of 1163; on 0 of 100 bills [0.0, 3.6]†) |
| Bahi (Patram + checks) | all header fields | 1300 | 95.3% [93.1, 97.0] | 99.8% (misses on 3 of 100 bills [0.6, 8.5]†) | 0.2% (3 of 1300; on 3 of 100 bills [0.6, 8.5]†) | 3 of 1300 | 0 of 1300 | 4.7% [3.0, 6.9] | 0.0% (0 of 1300; on 0 of 100 bills [0.0, 3.6]†) |
| Bahi (Patram + checks) | item tables | 100 | 96.0% [90.1, 98.9]† | 92.7% [87.5, 97.9] | 7.0% [3.0, 13.0] | 7 of 100 | n/a | 4.0% [1.1, 9.9]† | 0.0% [0.0, 3.6]† |
| Patram, one pass, accept all | printed fields | 1163 | 100.0% | 95.0% [93.6, 96.3] | 5.0% [3.7, 6.4] | 58 of 1163 | 0 of 1163 | 0.0% | 0.0% |
| Patram, one pass, accept all | all header fields | 1300 | 100.0% | 95.1% [93.5, 96.5] | 4.9% [3.5, 6.5] | 64 of 1300 | 0 of 1300 | 0.0% | 0.0% |
| Patram, one pass, accept all | item tables | 100 | 100.0% | 89.0% [82.0, 95.0] | 11.0% [5.0, 18.0] | 11 of 100 | n/a | 0.0% | 0.0% |
| Patram, one pass + our checks | printed fields | 1163 | 64.2% [61.8, 66.6] | 100.0% (misses on 0 of 100 bills [0.0, 3.6]†) | 0.0% (0 of 1163; on 0 of 100 bills [0.0, 3.6]†) | 0 of 1163 | 0 of 1163 | 35.8% [33.4, 38.2] | 0.0% (0 of 1163; on 0 of 100 bills [0.0, 3.6]†) |
| Patram, one pass + our checks | all header fields | 1300 | 59.7% [57.5, 61.8] | 99.9% (misses on 1 of 100 bills [0.0, 5.4]†) | 0.1% (1 of 1300; on 1 of 100 bills [0.0, 5.4]†) | 1 of 1300 | 0 of 1300 | 32.5% [30.3, 34.9] | 7.8% [7.2, 8.3] |
| Patram, one pass + our checks | item tables | 100 | 96.0% [90.1, 98.9]† | 92.7% [87.5, 97.9] | 7.0% [3.0, 13.0] | 7 of 100 | n/a | 4.0% [1.1, 9.9]† | 0.0% [0.0, 3.6]† |
| Tesseract + rules, accept all | printed fields | 1163 | 99.9% | 84.9% [81.1, 88.6] | 15.0% [11.4, 18.9] | 72 of 1163 | 103 of 1163 | 0.0% | 0.1% |
| Tesseract + rules, accept all | all header fields | 1300 | 99.9% | 86.5% [83.1, 89.9] | 13.5% [10.1, 16.9] | 72 of 1300 | 103 of 1300 | 0.0% | 0.1% |
| Tesseract + rules, accept all | item tables | 100 | 100.0% | 25.0% [17.0, 33.0] | 75.0% [67.0, 83.0] | 75 of 100 | n/a | 0.0% | 0.0% |
| Tesseract + rules + our checks | printed fields | 1163 | 71.6% [66.3, 76.9] | 98.8% [97.8, 99.5] | 0.9% [0.3, 1.5] | 5 of 1163 | 5 of 1163 | 21.6% [17.4, 26.1] | 6.8% [4.5, 9.3] |
| Tesseract + rules + our checks | all header fields | 1300 | 71.6% [66.1, 76.9] | 98.9% [98.0, 99.6] | 0.8% [0.3, 1.4] | 5 of 1300 | 5 of 1300 | 19.8% [16.2, 23.8] | 8.6% [6.0, 11.4] |
| Tesseract + rules + our checks | item tables | 100 | 69.0% [60.0, 78.0] | 36.2% [26.1, 46.4] | 44.0% [34.0, 54.0] | 44 of 100 | n/a | 31.0% [22.0, 40.0] | 0.0% [0.0, 3.6]† |

- Silent error: accepted and wrong, over everything in the row's scope. "All header fields" adds fields the page does not carry and fields that are covered. An item table is accepted as a whole; one missing, extra or wrong line makes it wrong.
- Right or wrong here is about the value the product keeps, not the text it read.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- Synthetic GST tax invoices from another author's generator, 4 layouts, clean, scanned and photographed renders. No legibility labels. Amount in words is printed on A4 layouts but not labelled, so not scored.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
