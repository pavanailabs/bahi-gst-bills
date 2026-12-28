### fatura: Bahi against each baseline

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | -2.0 points [-3.8, -0.2] | -2.0 points [-3.8, -0.2] | +27.5 points [+23.4, +31.4] | +27.5 points [+23.4, +31.4] |
| Bills with every critical field correct | -3.0 points [-9.0, +3.0], includes zero | -3.0 points [-9.0, +3.0], includes zero | +60.0 points [+50.0, +69.0] | +60.0 points [+50.0, +69.0] |
| Fields accepted (present) | -27.3 points [-31.3, -23.4] | +26.3 points [+22.9, +29.7] | -45.6 points [-48.3, -42.9] | +2.8 points [-1.2, +6.9], includes zero |
| Silent errors (header fields) | -2.2 points [-3.7, -0.8] | no events on either side | -29.1 points [-32.8, -25.5] | -4.3 points [-6.1, -2.7] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
