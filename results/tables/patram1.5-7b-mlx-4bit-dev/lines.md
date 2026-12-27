### Line items

| System | Lines found: precision | recall | F1 | Exact lines F1 | description | hsn | quantity | unit | rate | taxable_amount | gst_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 99.7% (misses on 1 of 60 bills [0.0, 8.9]†) | 99.8% (misses on 1 of 60 bills [0.0, 8.9]†) | 99.2% (misses on 1 of 60 bills [0.0, 8.9]†) | 99.4% (misses on 1 of 60 bills [0.0, 8.9]†) | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 100.0% (misses on 0 of 40 bills [0.0, 8.8]†) | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 100.0% (misses on 0 of 47 bills [0.0, 7.5]†) |
| Patram, one pass, accept all | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 99.7% (misses on 1 of 60 bills [0.0, 8.9]†) | 99.8% (misses on 1 of 60 bills [0.0, 8.9]†) | 99.2% (misses on 1 of 60 bills [0.0, 8.9]†) | 99.4% (misses on 1 of 60 bills [0.0, 8.9]†) | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 100.0% (misses on 0 of 40 bills [0.0, 8.8]†) | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 100.0% (misses on 0 of 47 bills [0.0, 7.5]†) |
| Tesseract + rules, accept all | 94.3% [91.5, 96.8] | 90.9% [83.3, 97.0] | 92.6% [88.3, 95.8] | 54.4% [43.1, 65.5] | 79.7% [71.6, 87.0] | 91.5% [82.4, 98.3] | 85.8% [76.2, 93.5] | 89.2% [78.8, 97.4] | 84.0% [73.9, 93.1] | 94.0% [88.0, 98.6] | 91.8% [85.2, 97.4] |

- Lines are matched one to one, first by equal taxable amount (most similar description first), then by description similarity of at least 0.6. Column accuracy is on matched lines. An exact line has every column right.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
