### Headline results on 30 synthetic bills

| System | Fields read correctly (present) | Bills with every critical field correct | Exact line items (F1) | Fields accepted (present) | Accuracy among accepted (present) | Silent errors (header fields) | Accepted item tables with an error | Planted problems caught | Clean bills given a false problem | Clean bills sent to a person | Bills that need no person |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 99.4% (misses on 1 of 30 bills [0.1, 17.2]†) | 90.0% [73.5, 97.9]† | 95.7% (misses on 1 of 30 bills [0.1, 17.2]†) | 95.8% [92.7, 98.3] | 100.0% (misses on 0 of 30 bills [0.0, 11.6]†) | 0.0% (0 of 450; on 0 of 30 bills [0.0, 11.6]†) | 1 of 28 | 87.5% [47.3, 99.7]† | 0.0% [0.0, 15.4]† | 9.1% [1.1, 29.2]† | 66.7% [50.0, 83.3] |
| Patram, one pass, accept all | 97.5% [96.1, 98.9] | 73.3% [56.7, 86.7] | 95.7% (misses on 1 of 30 bills [0.1, 17.2]†) | 100.0% | 97.5% [96.1, 98.9] | 2.4% [1.1, 3.8] | 1 of 30 | 12.5% | 0.0% | 0.0% | 96.7% |
| Patram, one pass + our checks | 97.5% [96.1, 98.9] | 73.3% [56.7, 86.7] | 95.7% (misses on 1 of 30 bills [0.1, 17.2]†) | 67.6% [63.6, 70.9] | 100.0% (misses on 0 of 30 bills [0.0, 11.6]†) | 0.2% (1 of 450; on 1 of 30 bills [0.1, 17.2]†) | 1 of 28 | 87.5% [47.3, 99.7]† | 18.2% [5.2, 40.3]† | 100.0% [84.6, 100.0]† | 0.0% [0.0, 11.6]† |
| Tesseract + rules, accept all | 89.2% [84.0, 94.1] | 53.3% [36.7, 70.0] | 69.9% [56.0, 81.1] | 99.7% | 89.4% [84.4, 94.2] | 8.9% [5.3, 12.7] | 22 of 30 | 0.0% | 0.0% | 4.5% | 96.7% |
| Tesseract + rules + our checks | 89.8% [84.5, 94.6] | 60.0% [43.3, 76.7] | 69.9% [56.0, 81.1] | 79.2% [73.1, 84.7] | 97.2% (misses on 4 of 30 bills [3.8, 30.7]†) | 1.8% (8 of 450; on 4 of 30 bills [3.8, 30.7]†) | 12 of 20 | 87.5% [47.3, 99.7]† | 63.6% [40.9, 81.8] | 95.5% [77.2, 99.9]† | 3.3% [0.1, 17.2]† |

- Accept-all systems run no checks. They hold back only what the model itself marks as unclear, or what is not a value of the right kind, so any problem they catch is caught that way.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- OCR engine: tesseract-5.5.3.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
