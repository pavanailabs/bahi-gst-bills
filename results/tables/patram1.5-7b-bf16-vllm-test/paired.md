### Bahi against each baseline, on the same bills

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | +3.2 points [+2.0, +4.8] | +2.8 points [+1.7, +4.3] | +18.3 points [+14.3, +22.6] | +17.5 points [+13.8, +21.6] |
| Bills with every critical field correct | +29.2 points [+21.7, +37.5] | +27.5 points [+20.0, +35.8] | +50.8 points [+41.7, +60.0] | +47.5 points [+38.3, +56.7] |
| Exact line items (F1) | +5.9 points [+2.0, +10.6] | +5.9 points [+2.0, +10.6] | +46.1 points [+38.0, +54.1] | +46.2 points [+38.1, +54.2] |
| Fields accepted (present) | -6.6 points [-9.1, -4.4] | +26.6 points [+23.7, +29.3] | -6.6 points [-9.2, -4.3] | +34.8 points [+29.8, +40.0] |
| Silent errors (header fields) | -3.2 points [-4.1, -2.2] | +0.1 points [-0.4, +0.6], includes zero | -15.5 points [-19.2, -12.2] | -0.6 points [-1.2, +0.1], includes zero |
| Bills with an accepted item table that has an error | -8.3 points [-13.3, -3.3] | +0.8 points; only 1 of 120 bills differ | -80.0 points [-86.7, -72.5] | -23.3 points [-31.7, -15.8] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
