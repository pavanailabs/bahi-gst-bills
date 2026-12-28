### indian_gst: line items

| System | Lines found: precision | recall | F1 | Exact lines F1 | description | hsn | quantity | unit | rate | taxable_amount | gst_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 99.2% (misses on 2 of 100 bills [0.2, 7.0]†) | 100.0% (misses on 0 of 100 bills [0.0, 3.6]†) | 99.6% (misses on 2 of 100 bills [0.2, 7.0]†) | 93.8% [89.1, 97.3] | 98.9% (misses on 4 of 100 bills [1.1, 9.9]†) | 97.0% [93.4, 99.5] | 99.4% (misses on 1 of 100 bills [0.0, 5.4]†) | 99.2% (misses on 2 of 100 bills [0.2, 7.0]†) | 98.6% (misses on 3 of 100 bills [0.6, 8.5]†) | 99.4% (misses on 1 of 100 bills [0.0, 5.4]†) | 98.1% (misses on 4 of 100 bills [1.1, 9.9]†) |
| Patram, one pass, accept all | 99.2% (misses on 2 of 100 bills [0.2, 7.0]†) | 100.0% (misses on 0 of 100 bills [0.0, 3.6]†) | 99.6% (misses on 2 of 100 bills [0.2, 7.0]†) | 93.8% [89.1, 97.3] | 98.9% (misses on 4 of 100 bills [1.1, 9.9]†) | 97.0% [93.4, 99.5] | 99.4% (misses on 1 of 100 bills [0.0, 5.4]†) | 99.2% (misses on 2 of 100 bills [0.2, 7.0]†) | 98.6% (misses on 3 of 100 bills [0.6, 8.5]†) | 99.4% (misses on 1 of 100 bills [0.0, 5.4]†) | 98.1% (misses on 4 of 100 bills [1.1, 9.9]†) |
| Tesseract + rules, accept all | 94.5% [89.7, 98.3] | 89.5% [83.2, 95.5] | 91.9% [87.1, 96.3] | 51.8% [42.9, 59.8] | 75.4% [69.8, 80.3] | 79.7% [70.4, 87.5] | 94.8% [91.8, 97.2] | 94.2% [91.2, 96.7] | 92.3% [88.6, 95.5] | 91.7% [86.6, 95.9] | 72.0% [62.0, 80.4] |

- Lines are matched one to one, first by equal taxable amount (most similar description first), then by description similarity of at least 0.6. Column accuracy is on matched lines. An exact line has every column right.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Prompts, thresholds, test data and scoring are as frozen at commit fd91844a76eb.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
