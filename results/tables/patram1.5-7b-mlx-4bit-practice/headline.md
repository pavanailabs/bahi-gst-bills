### Headline results on 24 synthetic bills

| System | Fields read correctly (present) | Bills with every critical field correct | Exact line items (F1) | Fields accepted (present) | Accuracy among accepted (present) | Silent errors (header fields) | Accepted item tables with an error | Planted problems caught | Clean bills given a false problem | Clean bills sent to a person | Bills that need no person |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 98.7% (misses on 4 of 24 bills [4.7, 37.4]†) | 95.8% [78.9, 99.9]† | 96.7% [93.5, 99.3] | 91.5% [85.6, 95.8] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 0.0% (0 of 360; on 0 of 24 bills [0.0, 14.2]†) | 0 of 18 | 100.0% [54.1, 100.0]† | 22.2% [6.4, 47.6]† | 50.0% [27.8, 72.2] | 37.5% [16.7, 58.3] |
| Patram, one pass, accept all | 90.9% [84.6, 95.1] | 41.7% [20.8, 58.3] | 96.7% [93.5, 99.3] | 99.7% | 91.2% [85.5, 95.1] | 8.6% [5.6, 12.8] | 5 of 24 | 0.0% | 0.0% | 0.0% | 95.8% |
| Patram, one pass + our checks | 90.9% [84.6, 95.1] | 41.7% [20.8, 58.3] | 96.7% [93.5, 99.3] | 58.0% [52.1, 62.9] | 100.0% (misses on 0 of 24 bills [0.0, 14.2]†) | 0.0% (0 of 360; on 0 of 24 bills [0.0, 14.2]†) | 0 of 18 | 83.3% [35.9, 99.6]† | 50.0% [27.8, 72.2] | 100.0% [81.5, 100.0]† | 0.0% [0.0, 14.2]† |
| Tesseract + rules, accept all | 85.3% [76.7, 92.3] | 54.2% [33.3, 75.0] | 45.0% [29.0, 61.0] | 99.7% | 85.6% [77.2, 92.4] | 12.5% [6.7, 19.7] | 21 of 24 | 0.0% | 0.0% | 5.6% | 95.8% |
| Tesseract + rules + our checks | 85.7% [76.9, 92.5] | 54.2% [33.3, 75.0] | 45.0% [29.0, 61.0] | 55.4% [44.2, 66.1] | 100.0% (misses on 0 of 23 bills [0.0, 14.8]†) | 0.0% (0 of 360; on 0 of 24 bills [0.0, 14.2]†) | 9 of 11 | 100.0% [54.1, 100.0]† | 66.7% [44.4, 88.9] | 100.0% [81.5, 100.0]† | 0.0% [0.0, 14.2]† |

- Accept-all systems run no checks. They hold back only what the model itself marks as unclear, or what is not a value of the right kind, so any problem they catch is caught that way.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- OCR engine: tesseract-5.5.3.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
