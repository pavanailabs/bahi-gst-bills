### Bahi against each baseline, on the same bills

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | +7.8 points [+3.6, +13.6] | +7.8 points [+3.6, +13.6] | +13.4 points [+6.6, +21.5] | +13.0 points [+6.4, +21.3] |
| Bills with every critical field correct | +54.2 points [+33.3, +75.0] | +54.2 points [+33.3, +75.0] | +41.7 points [+20.8, +62.5] | +41.7 points [+25.0, +62.5] |
| Exact line items (F1) | the same on all 24 bills | the same on all 24 bills | +51.7 points [+36.2, +67.3] | +51.7 points [+36.2, +67.3] |
| Fields accepted (present) | -8.1 points [-13.9, -4.0] | +33.6 points [+25.5, +41.0] | -8.1 points [-14.1, -3.8] | +36.2 points [+25.2, +47.4] |
| Silent errors (header fields) | -8.6 points [-12.8, -5.6] | no events on either side | -12.5 points [-19.7, -6.7] | no events on either side |
| Bills with an accepted item table that has an error | -20.8 points; only 5 of 24 bills differ | no events on either side | -87.5 points [-100.0, -75.0] | -37.5 points [-54.2, -20.8] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
