### indian_gst: Bahi against each baseline

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | +0.9 points [+0.0, +2.0], includes zero | +0.9 points [+0.0, +2.0], includes zero | +11.1 points [+7.3, +14.8] | +11.2 points [+7.5, +15.1] |
| Bills with every critical field correct | +13.0 points [+7.0, +20.0] | +13.0 points [+7.0, +20.0] | +18.0 points [+5.0, +32.0] | +16.0 points [+3.0, +30.0] |
| Exact line items (F1) | the same on all 100 bills | the same on all 100 bills | +42.1 points [+33.9, +50.3] | +42.1 points [+33.9, +50.3] |
| Fields accepted (present) | -5.0 points [-7.1, -3.3] | +30.8 points [+28.4, +33.2] | -4.9 points [-7.1, -3.2] | +23.4 points [+18.0, +28.8] |
| Silent errors (header fields) | -4.7 points [-6.2, -3.3] | +0.2 points; only 4 of 100 bills differ | -13.2 points [-16.7, -9.9] | -0.5 points [-1.2, +0.1], includes zero |
| Bills with an accepted item table that has an error | -4.0 points; only 4 of 100 bills differ | the same on all 100 bills | -68.0 points [-77.0, -59.0] | -37.0 points [-48.0, -25.0] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
