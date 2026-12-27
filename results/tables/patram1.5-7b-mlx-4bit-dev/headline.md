### Headline results on 60 synthetic bills

| System | Fields read correctly (present) | Bills with every critical field correct | Exact line items (F1) | Fields accepted (present) | Accuracy among accepted (present) | Silent errors (header fields) | Accepted item tables with an error | Planted problems caught | Clean bills given a false problem | Clean bills sent to a person | Bills that need no person |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 98.9% [98.1, 99.6] | 95.0% [86.1, 99.0]† | 99.2% (misses on 1 of 60 bills [0.0, 8.9]†) | 93.2% [89.9, 95.9] | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 0.0% (0 of 900; on 0 of 60 bills [0.0, 6.0]†) | 0 of 56 | 100.0% [78.2, 100.0]† | 6.7% [1.4, 18.3]† | 31.1% [17.8, 44.4] | 51.7% [40.0, 65.0] |
| Patram, one pass, accept all | 93.3% [91.4, 95.2] | 45.0% [31.7, 58.3] | 99.2% (misses on 1 of 60 bills [0.0, 8.9]†) | 99.7% | 93.6% [91.7, 95.4] | 6.0% [4.3, 7.7] | 1 of 60 | 13.3% | 0.0% | 2.2% | 95.0% |
| Patram, one pass + our checks | 94.3% [92.4, 96.1] | 53.3% [40.0, 65.0] | 99.2% (misses on 1 of 60 bills [0.0, 8.9]†) | 64.3% [61.4, 67.1] | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 0.1% (1 of 900; on 1 of 60 bills [0.0, 8.9]†) | 0 of 56 | 86.7% [59.5, 98.3]† | 35.6% [22.2, 48.9] | 100.0% [92.1, 100.0]† | 0.0% [0.0, 6.0]† |
| Tesseract + rules, accept all | 90.6% [85.6, 94.8] | 68.3% [56.7, 80.0] | 54.4% [43.1, 65.5] | 99.7% | 90.8% [86.0, 94.9] | 7.8% [4.3, 11.6] | 46 of 60 | 0.0% | 0.0% | 2.2% | 98.3% |
| Tesseract + rules + our checks | 90.4% [85.4, 94.9] | 73.3% [61.7, 83.3] | 54.4% [43.1, 65.5] | 68.4% [61.8, 74.9] | 100.0% (misses on 0 of 60 bills [0.0, 6.0]†) | 0.0% (0 of 900; on 0 of 60 bills [0.0, 6.0]†) | 20 of 34 | 100.0% [78.2, 100.0]† | 33.3% [20.0, 46.7] | 93.3% [81.7, 98.6]† | 5.0% [1.0, 13.9]† |

- Accept-all systems run no checks. They hold back only what the model itself marks as unclear, or what is not a value of the right kind, so any problem they catch is caught that way.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors). These are the same bills, so accepted shares and silent errors here are optimistic.
- OCR engine: tesseract-5.5.3.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
