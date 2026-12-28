### Line items

| System | Lines found: precision | recall | F1 | Exact lines F1 | description | hsn | quantity | unit | rate | taxable_amount | gst_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 99.7% (misses on 2 of 120 bills [0.2, 5.9]†) | 99.2% (misses on 3 of 120 bills [0.5, 7.1]†) | 99.5% [98.8, 99.9] | 97.8% [95.8, 99.3] | 99.2% (misses on 4 of 120 bills [0.9, 8.3]†) | 99.2% (misses on 2 of 120 bills [0.2, 5.9]†) | 100.0% (misses on 0 of 120 bills [0.0, 3.0]†) | 100.0% (misses on 0 of 78 bills [0.0, 4.6]†) | 99.7% (misses on 2 of 120 bills [0.2, 5.9]†) | 99.9% (misses on 1 of 120 bills [0.0, 4.6]†) | 100.0% (misses on 0 of 105 bills [0.0, 3.5]†) |
| Patram, one pass, accept all | 99.7% (misses on 2 of 120 bills [0.2, 5.9]†) | 98.4% [96.8, 99.6] | 99.1% [98.3, 99.7] | 97.0% [94.8, 98.7] | 98.8% [97.5, 99.7] | 98.9% (misses on 3 of 120 bills [0.5, 7.1]†) | 100.0% (misses on 0 of 120 bills [0.0, 3.0]†) | 100.0% (misses on 0 of 78 bills [0.0, 4.6]†) | 99.7% (misses on 2 of 120 bills [0.2, 5.9]†) | 99.9% (misses on 1 of 120 bills [0.0, 4.6]†) | 100.0% (misses on 0 of 105 bills [0.0, 3.5]†) |
| Tesseract + rules, accept all | 94.7% [91.9, 96.8] | 90.5% [85.2, 95.3] | 92.5% [89.1, 95.5] | 46.9% [39.6, 54.0] | 70.9% [65.1, 76.2] | 84.0% [77.7, 89.5] | 75.5% [68.9, 81.7] | 84.1% [77.5, 89.5] | 82.1% [75.9, 88.1] | 94.2% [91.5, 96.6] | 87.1% [80.6, 92.5] |

- Lines are matched one to one, first by equal taxable amount (most similar description first), then by description similarity of at least 0.6. Column accuracy is on matched lines. An exact line has every column right.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
