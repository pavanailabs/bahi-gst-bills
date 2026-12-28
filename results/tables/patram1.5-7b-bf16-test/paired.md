### Bahi against each baseline, on the same bills

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | +3.2 points [+2.0, +4.7] | +2.8 points [+1.7, +4.3] | +18.1 points [+14.1, +22.5] | +17.3 points [+13.6, +21.5] |
| Bills with every critical field correct | +28.3 points [+20.8, +36.7] | +26.7 points [+19.2, +35.0] | +50.0 points [+40.8, +59.2] | +46.7 points [+37.5, +55.8] |
| Exact line items (F1) | +4.8 points [+1.5, +8.9] | +4.8 points [+1.5, +8.9] | +45.4 points [+37.3, +53.6] | +45.5 points [+37.3, +53.8] |
| Fields accepted (present) | -6.5 points [-9.0, -4.3] | +27.2 points [+24.1, +30.0] | -6.5 points [-9.1, -4.1] | +35.0 points [+29.9, +40.1] |
| Silent errors (header fields) | -3.2 points [-4.1, -2.2] | +0.3 points [-0.2, +1.1], includes zero | -15.3 points [-19.1, -11.9] | -0.4 points [-1.1, +0.5], includes zero |
| Bills with an accepted item table that has an error | -7.5 points [-12.5, -3.3] | +0.8 points; only 1 of 120 bills differ | -80.0 points [-86.7, -72.5] | -23.3 points [-31.7, -15.8] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
