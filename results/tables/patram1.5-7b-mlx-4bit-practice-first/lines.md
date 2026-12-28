### Line items

| System | Lines found: precision | recall | F1 | Exact lines F1 | description | hsn | quantity | unit | rate | taxable_amount | gst_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 98.7% (misses on 2 of 24 bills [1.0, 27.0]†) | 99.3% (misses on 2 of 24 bills [1.0, 27.0]†) | 96.7% [93.5, 99.3] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 97.8% (misses on 2 of 24 bills [1.0, 27.0]†) | 98.9% (misses on 1 of 19 bills [0.1, 26.0]†) | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 99.6% (misses on 1 of 24 bills [0.1, 21.1]†) | 100.0% (misses on 0 of 23 bills [0.0, 14.8]†) |
| Patram, one pass, accept all | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 98.7% (misses on 2 of 24 bills [1.0, 27.0]†) | 99.3% (misses on 2 of 24 bills [1.0, 27.0]†) | 96.7% [93.5, 99.3] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 97.8% (misses on 2 of 24 bills [1.0, 27.0]†) | 98.9% (misses on 1 of 19 bills [0.1, 26.0]†) | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 99.6% (misses on 1 of 24 bills [0.1, 21.1]†) | 100.0% (misses on 0 of 23 bills [0.0, 14.8]†) |
| Tesseract + rules, accept all | 95.0% [89.9, 98.6] | 83.8% [70.8, 94.4] | 89.1% [79.7, 95.8] | 45.0% [29.0, 61.0] | 69.8% [56.9, 80.4] | 90.1% [80.4, 97.0] | 81.8% [70.3, 91.0] | 76.2% [56.9, 89.9] | 78.6% [62.9, 92.0] | 91.7% [81.6, 98.6] | 81.5% [67.0, 93.0] |

- Lines are matched one to one, first by equal taxable amount (most similar description first), then by description similarity of at least 0.6. Column accuracy is on matched lines. An exact line has every column right.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
