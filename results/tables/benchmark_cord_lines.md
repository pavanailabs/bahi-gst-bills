### cord: line items

| System | Lines found: precision | recall | F1 | Exact lines F1 | description | quantity | rate | taxable_amount |
|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 88.6% [82.2, 94.5] | 94.4% [89.5, 98.1] | 91.4% [87.4, 95.0] | 47.2% [37.1, 57.0] | 75.6% [66.4, 83.7] | 98.7% (misses on 3 of 87 bills [0.7, 9.7]†) | 90.9% (misses on 4 of 34 bills [3.3, 27.5]†) | 67.0% [55.2, 78.7] |
| Patram, one pass, accept all | 85.9% [79.5, 92.1] | 95.5% [91.2, 98.6] | 90.4% [86.5, 94.2] | 30.0% [21.5, 39.7] | 74.1% [64.4, 82.4] | 98.7% (misses on 3 of 87 bills [0.7, 9.7]†) | 90.9% (misses on 4 of 34 bills [3.3, 27.5]†) | 45.1% [33.6, 57.4] |
| Tesseract + rules, accept all | 73.1% [65.3, 80.5] | 44.6% [36.0, 52.6] | 55.4% [47.3, 62.5] | 12.1% [7.4, 17.7] | 46.1% [33.3, 57.6] | 55.3% [42.4, 68.3] | 12.9% (4 of 31; on 3 of 21 bills [3.0, 36.3]†) | 77.3% [69.8, 84.9] |

- Lines are matched one to one, first by equal taxable amount (most similar description first), then by description similarity of at least 0.6. Column accuracy is on matched lines. An exact line has every column right.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
