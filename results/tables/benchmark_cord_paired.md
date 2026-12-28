### cord: Bahi against each baseline

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | +0.9 points [-3.6, +5.3], includes zero | +0.9 points [-3.6, +5.3], includes zero | +63.8 points [+54.2, +72.6] | +65.5 points [+56.2, +74.4] |
| Bills with every critical field correct | +1.1 points [-4.3, +6.5], includes zero | +1.1 points [-4.3, +6.5], includes zero | +63.2 points [+53.1, +72.9] | +64.2 points [+53.8, +73.7] |
| Exact line items (F1) | +17.2 points [+7.9, +27.7] | +17.2 points [+7.9, +27.7] | +35.1 points [+23.7, +46.6] | +35.1 points [+23.7, +46.6] |
| Fields accepted (present) | -16.4 points [-25.2, -8.2] | +76.7 points [+68.7, +84.5] | -23.3 points [-31.3, -15.5] | +62.9 points [+52.1, +72.9] |
| Silent errors (header fields) | -11.2 points [-19.2, -3.7] | +21.6 points [+13.8, +29.7] | -59.5 points [-68.4, -50.0] | +18.1 points [+10.6, +25.9] |
| Bills with an accepted item table that has an error | -43.0 points [-53.0, -33.0] | +20.0 points [+12.0, +28.0] | -51.0 points [-61.0, -41.0] | +34.0 points [+22.0, +45.0] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
