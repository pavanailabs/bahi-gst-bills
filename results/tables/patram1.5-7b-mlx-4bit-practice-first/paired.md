### Bahi against each baseline, on the same bills

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | +5.5 points [+1.9, +10.0] | +5.5 points [+1.9, +10.0] | +11.1 points [+3.3, +19.9] | +10.7 points [+3.0, +19.5] |
| Bills with every critical field correct | +45.8 points [+25.0, +66.7] | +45.8 points [+25.0, +66.7] | +33.3 points [+12.5, +54.2] | +33.3 points [+12.5, +54.2] |
| Exact line items (F1) | the same on all 24 bills | the same on all 24 bills | +51.7 points [+36.2, +67.3] | +51.7 points [+36.2, +67.3] |
| Fields accepted (present) | -8.8 points [-14.4, -4.8] | +32.9 points [+24.9, +39.9] | -8.8 points [-14.6, -4.5] | +35.5 points [+24.5, +47.0] |
| Silent errors (header fields) | -7.2 points [-10.3, -4.7] | +1.4 points; only 3 of 24 bills differ | -11.1 points [-18.1, -5.0] | +1.4 points; only 3 of 24 bills differ |
| Bills with an accepted item table that has an error | -20.8 points; only 5 of 24 bills differ | no events on either side | -87.5 points [-100.0, -75.0] | -37.5 points [-54.2, -20.8] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
