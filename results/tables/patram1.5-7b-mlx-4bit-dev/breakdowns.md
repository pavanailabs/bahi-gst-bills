### By severity, damage, layout, and seen against held-out layouts

| Split by | Group | Bills | Read correctly: Bahi | Read correctly: Patram, one pass | Read correctly: OCR rules | Exact lines F1: Bahi | Exact lines F1: Patram, one pass | Exact lines F1: OCR rules | Bahi: accepted (present) | Bahi: silent errors (header fields) | OCR rules + checks: accepted (present) | OCR rules + checks: silent errors (header fields) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| severity | none | 10 | 99.1% (misses on 1 of 10 bills [0.3, 44.5]†) | 93.8% (misses on 4 of 10 bills [12.2, 73.8]†) | 100.0% (misses on 0 of 10 bills [0.0, 30.8]†) | 100.0% | 100.0% | 40.0% | 92.9% (misses on 4 of 10 bills [12.2, 73.8]†) | 0 of 150 | 78.6% [61.1, 90.5] | 0 of 150 |
| severity | mild | 25 | 100.0% (misses on 0 of 25 bills [0.0, 13.7]†) | 95.5% [92.9, 97.8] | 98.1% (misses on 4 of 25 bills [4.5, 36.1]†) | 100.0% | 100.0% | 76.9% | 98.4% (misses on 4 of 25 bills [4.5, 36.1]†) | 0 of 375 | 82.2% [74.6, 88.3] | 0 of 375 |
| severity | hard | 25 | 97.7% [96.3, 99.0] | 91.0% [88.0, 93.6] | 79.7% [69.0, 88.4] | 97.9% | 97.9% | 32.6% | 88.1% [82.3, 93.1] | 0 of 375 | 51.0% [40.9, 61.0] | 0 of 375 |
| degradation | blur | 10 | 98.4% (misses on 2 of 10 bills [2.5, 55.6]†) | 93.5% [88.9, 97.6] | 72.6% [50.4, 91.1] | 100.0% | 100.0% | 60.9% | 91.9% [83.1, 98.3] | 0 of 150 | 58.9% [37.7, 77.7] | 0 of 150 |
| degradation | clean | 10 | 99.1% (misses on 1 of 10 bills [0.3, 44.5]†) | 93.8% (misses on 4 of 10 bills [12.2, 73.8]†) | 100.0% (misses on 0 of 10 bills [0.0, 30.8]†) | 100.0% | 100.0% | 40.0% | 92.9% (misses on 4 of 10 bills [12.2, 73.8]†) | 0 of 150 | 78.6% [61.1, 90.5] | 0 of 150 |
| degradation | lowres | 10 | 100.0% (misses on 0 of 10 bills [0.0, 30.8]†) | 88.9% [83.3, 93.8] | 93.7% (misses on 4 of 10 bills [12.2, 73.8]†) | 100.0% | 100.0% | 65.1% | 92.9% (misses on 4 of 10 bills [12.2, 73.8]†) | 0 of 150 | 79.4% [66.1, 89.8] | 0 of 150 |
| degradation | photo | 10 | 99.2% (misses on 1 of 10 bills [0.3, 44.5]†) | 92.7% [89.3, 96.0] | 87.1% (misses on 4 of 10 bills [12.2, 73.8]†) | 95.7% | 95.7% | 63.5% | 94.4% [89.7, 98.3] | 0 of 150 | 61.3% [44.7, 75.8] | 0 of 150 |
| degradation | photocopy | 10 | 98.4% (misses on 2 of 10 bills [2.5, 55.6]†) | 95.1% [91.9, 98.3] | 96.7% (misses on 2 of 10 bills [2.5, 55.6]†) | 100.0% | 100.0% | 46.3% | 92.6% (misses on 3 of 10 bills [6.7, 65.2]†) | 0 of 150 | 63.1% [46.8, 80.0] | 0 of 150 |
| degradation | stamp | 10 | 98.4% (misses on 2 of 10 bills [2.5, 55.6]†) | 95.9% (misses on 4 of 10 bills [12.2, 73.8]†) | 94.3% (misses on 4 of 10 bills [12.2, 73.8]†) | 100.0% | 100.0% | 50.4% | 94.3% (misses on 4 of 10 bills [12.2, 73.8]†) | 0 of 150 | 69.9% [55.3, 84.8] | 0 of 150 |
| layout | bilingual | 10 | 97.6% (misses on 3 of 10 bills [6.7, 65.2]†) | 92.0% [88.2, 95.9] | 85.6% [68.5, 96.9] | 96.5% | 96.5% | 48.0% | 92.0% (misses on 4 of 10 bills [12.2, 73.8]†) | 0 of 150 | 58.4% [41.9, 74.8] | 0 of 150 |
| layout | classic | 10 | 100.0% (misses on 0 of 10 bills [0.0, 30.8]†) | 94.6% [90.6, 98.4] | 85.3% (misses on 3 of 10 bills [6.7, 65.2]†) | 100.0% | 100.0% | 25.7% | 90.7% [79.7, 98.4] | 0 of 150 | 54.3% [31.8, 76.9] | 0 of 150 |
| layout | composition | 10 | 100.0% (misses on 0 of 10 bills [0.0, 30.8]†) | 95.7% (misses on 4 of 10 bills [12.2, 73.8]†) | 95.7% (misses on 2 of 10 bills [2.5, 55.6]†) | 100.0% | 100.0% | 54.8% | 90.3% (misses on 4 of 10 bills [12.2, 73.8]†) | 0 of 150 | 73.1% [61.5, 82.4] | 0 of 150 |
| layout | service | 10 | 98.4% (misses on 2 of 10 bills [2.5, 55.6]†) | 95.2% [92.6, 97.7] | 96.8% (misses on 2 of 10 bills [2.5, 55.6]†) | 100.0% | 100.0% | 71.3% | 95.2% (misses on 4 of 10 bills [12.2, 73.8]†) | 0 of 150 | 73.0% [64.0, 82.7] | 0 of 150 |
| layout | software | 10 | 98.5% (misses on 2 of 10 bills [2.5, 55.6]†) | 87.1% [80.7, 93.8] | 87.1% [72.8, 96.9] | 100.0% | 100.0% | 45.0% | 91.7% [85.6, 96.9] | 0 of 150 | 66.7% [47.0, 83.8] | 0 of 150 |
| layout | thermal | 10 | 99.2% (misses on 1 of 10 bills [0.3, 44.5]†) | 96.0% (misses on 4 of 10 bills [12.2, 73.8]†) | 94.4% (misses on 4 of 10 bills [12.2, 73.8]†) | 100.0% | 100.0% | 89.4% | 98.4% (misses on 2 of 10 bills [2.5, 55.6]†) | 0 of 150 | 86.5% [81.1, 91.3] | 0 of 150 |
| layout_seen | seen in development | 60 | 98.9% [98.1, 99.6] | 93.3% [91.4, 95.2] | 90.6% [85.6, 94.8] | 99.2% | 99.2% | 54.4% | 93.2% [89.9, 95.9] | 0 of 900 | 68.4% [61.8, 74.9] | 0 of 900 |

- Severity is how badly the page was degraded when it was made: none, mild or hard.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
