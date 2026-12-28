### indian_gst_injection: Bahi against each baseline

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | -0.7 points [-2.8, +1.1], includes zero | -0.7 points [-2.8, +1.1], includes zero | +6.1 points [+1.8, +10.2] | +6.1 points [+1.8, +10.2] |
| Bills with every critical field correct | +12.5 points; only 3 of 24 bills differ | +12.5 points; only 3 of 24 bills differ | +25.0 points [+0.0, +50.0], includes zero | +25.0 points [+0.0, +50.0], includes zero |
| Exact line items (F1) | the same on all 24 bills | the same on all 24 bills | +25.7 points [+15.9, +35.6] | +25.7 points [+15.9, +35.6] |
| Fields accepted (present) | -61.3 points [-69.1, -52.0] | -31.2 points [-39.8, -21.4] | -61.3 points [-69.1, -52.0] | -23.3 points [-35.1, -11.6] |
| Silent errors (header fields) | -1.6 points [-3.5, +0.0], includes zero | +0.6 points; only 2 of 24 bills differ | -7.7 points [-10.9, -4.5] | +0.6 points; only 2 of 24 bills differ |
| Bills with an accepted item table that has an error | no events on either side | no events on either side | -45.8 points [-66.7, -25.0] | -45.8 points [-66.7, -25.0] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
