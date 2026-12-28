### Line items

| System | Lines found: precision | recall | F1 | Exact lines F1 | description | hsn | quantity | unit | rate | taxable_amount | gst_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 100.0% (misses on 0 of 120 bills [0.0, 3.0]†) | 99.5% (misses on 1 of 120 bills [0.0, 4.6]†) | 99.8% (misses on 1 of 120 bills [0.0, 4.6]†) | 98.5% (misses on 4 of 120 bills [0.9, 8.3]†) | 98.9% (misses on 3 of 120 bills [0.5, 7.1]†) | 99.5% (misses on 2 of 120 bills [0.2, 5.9]†) | 99.8% (misses on 1 of 120 bills [0.0, 4.6]†) | 100.0% (misses on 0 of 75 bills [0.0, 4.8]†) | 99.7% (misses on 2 of 120 bills [0.2, 5.9]†) | 99.8% (misses on 1 of 120 bills [0.0, 4.6]†) | 99.8% (misses on 1 of 100 bills [0.0, 5.4]†) |
| Patram, one pass, accept all | 100.0% (misses on 0 of 120 bills [0.0, 3.0]†) | 99.1% (misses on 2 of 120 bills [0.2, 5.9]†) | 99.5% (misses on 2 of 120 bills [0.2, 5.9]†) | 97.5% [94.7, 99.6] | 98.9% (misses on 3 of 120 bills [0.5, 7.1]†) | 99.5% (misses on 2 of 120 bills [0.2, 5.9]†) | 99.8% (misses on 1 of 120 bills [0.0, 4.6]†) | 100.0% (misses on 0 of 75 bills [0.0, 4.8]†) | 99.7% (misses on 2 of 120 bills [0.2, 5.9]†) | 99.0% (misses on 2 of 120 bills [0.2, 5.9]†) | 98.9% (misses on 2 of 100 bills [0.2, 7.0]†) |
| Tesseract + rules, accept all | 93.8% [91.6, 95.7] | 90.2% [84.8, 94.8] | 91.9% [88.6, 94.9] | 52.0% [43.7, 60.4] | 73.2% [66.8, 79.2] | 88.6% [83.0, 93.2] | 80.2% [73.7, 85.9] | 84.7% [76.1, 91.5] | 86.0% [81.0, 90.3] | 92.5% [88.6, 95.7] | 90.8% [85.5, 94.8] |

- Lines are matched one to one, first by equal taxable amount (most similar description first), then by description similarity of at least 0.6. Column accuracy is on matched lines. An exact line has every column right.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Prompts, thresholds, test data and scoring are as frozen at commit fd91844a76eb.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
