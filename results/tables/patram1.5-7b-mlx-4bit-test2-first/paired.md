### Bahi against each baseline, on the same bills

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | +4.9 points [+3.6, +6.2] | +4.2 points [+3.0, +5.4] | +14.9 points [+11.3, +18.6] | +14.4 points [+10.9, +18.0] |
| Bills with every critical field correct | +34.2 points [+25.8, +43.3] | +29.2 points [+20.8, +37.5] | +40.0 points [+30.0, +50.8] | +38.3 points [+28.3, +49.2] |
| Exact line items (F1) | +0.7 points; only 2 of 120 bills differ | +0.7 points; only 2 of 120 bills differ | +50.8 points [+43.9, +58.2] | +50.7 points [+43.9, +58.2] |
| Fields accepted (present) | -9.0 points [-11.6, -6.7] | +28.7 points [+25.5, +32.2] | -8.8 points [-11.4, -6.5] | +31.4 points [+26.7, +36.1] |
| Silent errors (header fields) | -5.9 points [-7.3, -4.6] | +0.3 points [-0.4, +1.2], includes zero | -13.3 points [-16.2, -10.2] | -0.2 points [-0.9, +0.7], includes zero |
| Bills with an accepted item table that has an error | -6.7 points [-11.7, -2.5] | +1.7 points; only 2 of 120 bills differ | -81.7 points [-88.3, -75.0] | -29.2 points [-38.3, -20.0] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
