### Bahi against each baseline, on the same bills

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | +6.5 points [+4.9, +8.3] | +5.8 points [+4.2, +7.5] | +16.5 points [+13.3, +19.8] | +16.0 points [+12.8, +19.3] |
| Bills with every critical field correct | +41.7 points [+33.3, +50.8] | +36.7 points [+28.3, +45.8] | +47.5 points [+38.3, +56.7] | +45.8 points [+37.5, +55.0] |
| Exact line items (F1) | +0.8 points; only 3 of 120 bills differ | +0.8 points; only 3 of 120 bills differ | +50.8 points [+43.9, +58.3] | +50.8 points [+43.9, +58.3] |
| Fields accepted (present) | -8.5 points [-11.0, -6.2] | +29.3 points [+26.1, +32.8] | -8.3 points [-10.8, -6.0] | +31.9 points [+27.2, +36.8] |
| Silent errors (header fields) | -6.6 points [-8.2, -5.1] | -0.3 points; only 4 of 120 bills differ | -14.0 points [-16.7, -11.3] | -0.8 points [-1.3, -0.4] |
| Bills with an accepted item table that has an error | -7.5 points [-12.5, -3.3] | +0.8 points; only 1 of 120 bills differ | -82.5 points [-89.2, -75.8] | -30.0 points [-38.3, -20.8] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
