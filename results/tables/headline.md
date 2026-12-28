### Headline results on 120 synthetic bills

| System | Fields read correctly (present) | Bills with every critical field correct | Exact line items (F1) | Fields accepted (present) | Accuracy among accepted (present) | Silent errors (header fields) | Accepted item tables with an error | Planted problems caught | Clean bills given a false problem | Clean bills sent to a person | Bills that need no person |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 98.3% [97.1, 99.4] | 91.7% [86.7, 95.8] | 98.5% (misses on 4 of 120 bills [0.9, 8.3]†) | 91.8% [89.0, 94.1] | 99.0% (misses on 3 of 120 bills [0.5, 7.1]†) | 0.7% (13 of 1800; on 3 of 120 bills [0.5, 7.1]†) | 3 of 111 | 100.0% [88.4, 100.0]† | 3.3% [0.7, 9.4]† | 40.0% [28.9, 50.0] | 45.0% [35.8, 54.2] |
| Patram, one pass, accept all | 93.8% [92.1, 95.3] | 55.0% [45.8, 63.3] | 97.5% [94.7, 99.6] | 100.0% | 93.8% [92.1, 95.3] | 5.9% [4.6, 7.4] | 6 of 120 | 6.7% | 0.0% | 0.0% | 98.3% |
| Patram, one pass + our checks | 94.7% [93.0, 96.1] | 60.8% [52.5, 69.2] | 97.5% [94.7, 99.6] | 62.7% [60.4, 65.0] | 99.7% (misses on 3 of 120 bills [0.5, 7.1]†) | 0.3% [0.1, 0.6] | 2 of 106 | 80.0% [66.7, 93.3] | 25.6% [16.7, 34.5] | 100.0% [96.0, 100.0]† | 0.0% [0.0, 3.0]† |
| Tesseract + rules, accept all | 80.9% [76.3, 84.9] | 45.0% [36.7, 54.2] | 52.0% [43.7, 60.4] | 99.5% | 81.3% [76.9, 85.3] | 15.8% [12.4, 19.5] | 98 of 120 | 0.0% | 0.0% | 7.8% | 93.3% |
| Tesseract + rules + our checks | 81.6% [77.3, 85.5] | 48.3% [39.2, 57.5] | 51.9% [43.6, 60.3] | 58.0% [52.6, 63.2] | 98.3% [97.2, 99.2] | 0.8% [0.4, 1.3] | 30 of 52 | 93.3% [77.9, 99.2]† | 60.0% [50.0, 70.0] | 96.7% [90.6, 99.3]† | 2.5% [0.5, 7.1]† |

- Accept-all systems run no checks. They hold back only what the model itself marks as unclear, or what is not a value of the right kind, so any problem they catch is caught that way.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- OCR engine: tesseract-5.5.3.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
