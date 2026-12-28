### Bahi against each baseline, on the same bills

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | +1.9 points [+0.0, +3.7], includes zero | +1.9 points [+0.0, +3.7], includes zero | +10.2 points [+5.6, +15.3] | +9.7 points [+5.0, +14.8] |
| Bills with every critical field correct | +16.7 points [+0.0, +33.3], includes zero | +16.7 points [+0.0, +33.3], includes zero | +36.7 points [+16.7, +56.7] | +30.0 points [+10.0, +46.7] |
| Exact line items (F1) | the same on all 30 bills | the same on all 30 bills | +25.8 points [+15.8, +38.4] | +25.8 points [+15.8, +38.4] |
| Fields accepted (present) | -4.2 points [-7.3, -1.7] | +28.3 points [+24.9, +31.7] | -3.9 points [-7.2, -1.3] | +16.6 points [+10.8, +23.4] |
| Silent errors (header fields) | -2.4 points [-3.8, -1.1] | -0.2 points; only 1 of 30 bills differ | -8.9 points [-12.7, -5.3] | -1.8 points; only 4 of 30 bills differ |
| Bills with an accepted item table that has an error | the same on all 30 bills | the same on all 30 bills | -70.0 points [-86.7, -53.3] | -36.7 points [-56.7, -16.7] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
