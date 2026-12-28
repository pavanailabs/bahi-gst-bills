### Headline results on 120 synthetic bills

| System | Fields read correctly (present) | Bills with every critical field correct | Exact line items (F1) | Fields accepted (present) | Accuracy among accepted (present) | Silent errors (header fields) | Accepted item tables with an error | Planted problems caught | Clean bills given a false problem | Clean bills sent to a person | Bills that need no person |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 98.9% [97.9, 99.7] | 95.0% [90.8, 98.3] | 97.4% [94.1, 99.7] | 93.0% [90.5, 95.3] | 99.4% (misses on 3 of 120 bills [0.5, 7.1]†) | 0.4% (8 of 1800; on 3 of 120 bills [0.5, 7.1]†) | 2 of 109 | 100.0% [88.4, 100.0]† | 2.2% [0.3, 7.8]† | 33.3% [23.3, 42.2] | 50.0% [41.7, 59.2] |
| Patram, one pass, accept all | 95.7% [94.0, 97.2] | 66.7% [58.3, 75.0] | 92.6% [87.4, 96.9] | 99.5% | 96.2% [94.8, 97.4] | 3.6% [2.6, 4.8] | 11 of 120 | 10.0% | 0.0% | 3.3% | 95.0% |
| Patram, one pass + our checks | 96.1% [94.4, 97.5] | 68.3% [60.0, 76.7] | 92.6% [87.4, 96.9] | 65.8% [63.6, 67.9] | 100.0% (misses on 0 of 119 bills [0.0, 3.1]†) | 0.2% (3 of 1800; on 3 of 120 bills [0.5, 7.1]†) | 1 of 101 | 80.0% [66.7, 93.3] | 24.4% [15.6, 34.4] | 100.0% [96.0, 100.0]† | 0.0% [0.0, 3.0]† |
| Tesseract + rules, accept all | 80.9% [76.3, 84.9] | 45.0% [36.7, 54.2] | 52.0% [43.7, 60.4] | 99.5% | 81.3% [76.9, 85.3] | 15.8% [12.4, 19.5] | 98 of 120 | 0.0% | 0.0% | 7.8% | 93.3% |
| Tesseract + rules + our checks | 81.6% [77.3, 85.5] | 48.3% [39.2, 57.5] | 51.9% [43.6, 60.3] | 58.0% [52.6, 63.2] | 98.3% [97.2, 99.2] | 0.8% [0.4, 1.3] | 30 of 52 | 93.3% [77.9, 99.2]† | 60.0% [50.0, 70.0] | 96.7% [90.6, 99.3]† | 2.5% [0.5, 7.1]† |

- Accept-all systems run no checks. They hold back only what the model itself marks as unclear, or what is not a value of the right kind, so any problem they catch is caught that way.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- OCR engine: tesseract-5.5.3.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
