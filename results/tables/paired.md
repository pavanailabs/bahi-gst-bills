### Bahi against each baseline, on the same bills

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | +4.5 points [+3.3, +5.7] | +3.7 points [+2.6, +4.7] | +17.4 points [+13.4, +22.0] | +16.7 points [+12.8, +21.0] |
| Bills with every critical field correct | +36.7 points [+28.3, +45.0] | +30.8 points [+22.5, +39.2] | +46.7 points [+36.7, +56.7] | +43.3 points [+33.3, +53.3] |
| Exact line items (F1) | +1.0 points; only 2 of 120 bills differ | +1.0 points; only 2 of 120 bills differ | +46.5 points [+38.4, +54.5] | +46.6 points [+38.5, +54.7] |
| Fields accepted (present) | -8.2 points [-11.0, -5.9] | +29.0 points [+25.5, +32.1] | -7.7 points [-10.5, -5.3] | +33.7 points [+29.0, +39.1] |
| Silent errors (header fields) | -5.2 points [-6.3, -3.9] | +0.4 points [-0.4, +1.4], includes zero | -15.1 points [-18.9, -11.5] | -0.1 points [-1.1, +1.0], includes zero |
| Bills with an accepted item table that has an error | -2.5 points; only 3 of 120 bills differ | +0.8 points; only 1 of 120 bills differ | -79.2 points [-85.8, -71.7] | -22.5 points [-30.0, -15.0] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
