### Headline results on 120 synthetic bills

| System | Fields read correctly (present) | Bills with every critical field correct | Exact line items (F1) | Fields accepted (present) | Accuracy among accepted (present) | Silent errors (header fields) | Accepted item tables with an error | Planted problems caught | Clean bills given a false problem | Clean bills sent to a person | Bills that need no person |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 97.8% [96.5, 98.9] | 86.7% [80.8, 92.5] | 97.7% [95.8, 99.2] | 90.8% [88.1, 93.1] | 99.1% (misses on 4 of 120 bills [0.9, 8.3]†) | 0.7% (12 of 1800; on 4 of 120 bills [0.9, 8.3]†) | 5 of 107 | 100.0% [88.4, 100.0]† | 4.4% [1.2, 11.0]† | 48.9% [38.9, 58.9] | 38.3% [30.0, 47.5] |
| Patram, one pass, accept all | 92.9% [91.1, 94.6] | 52.5% [43.3, 61.7] | 97.0% [94.8, 98.7] | 99.8% | 93.1% [91.3, 94.8] | 6.6% [5.1, 8.2] | 13 of 120 | 6.7% | 0.0% | 4.4% | 95.0% |
| Patram, one pass + our checks | 93.6% [91.8, 95.3] | 57.5% [48.3, 66.7] | 97.0% [94.8, 98.7] | 62.0% [59.5, 64.3] | 99.6% (misses on 2 of 120 bills [0.2, 5.9]†) | 0.3% (6 of 1800; on 4 of 120 bills [0.9, 8.3]†) | 3 of 101 | 83.3% [70.0, 96.7] | 37.8% [27.8, 47.8] | 100.0% [96.0, 100.0]† | 0.0% [0.0, 3.0]† |
| Tesseract + rules, accept all | 82.9% [79.6, 86.3] | 46.7% [38.3, 55.0] | 46.9% [39.6, 54.0] | 99.6% | 83.2% [79.9, 86.6] | 14.0% [11.3, 16.7] | 103 of 120 | 0.0% | 0.0% | 3.3% | 95.0% |
| Tesseract + rules + our checks | 83.4% [80.1, 86.6] | 48.3% [40.0, 56.7] | 47.0% [39.6, 54.0] | 59.4% [54.6, 64.3] | 98.3% [97.4, 99.1] | 0.8% [0.4, 1.3] | 40 of 56 | 100.0% [88.4, 100.0]† | 63.3% [53.3, 73.3] | 97.8% [92.2, 99.7]† | 1.7% [0.2, 5.9]† |

- Accept-all systems run no checks. They hold back only what the model itself marks as unclear, or what is not a value of the right kind, so any problem they catch is caught that way.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- OCR engine: tesseract-5.5.3.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
