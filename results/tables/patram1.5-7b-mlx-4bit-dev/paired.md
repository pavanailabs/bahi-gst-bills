### Bahi against each baseline, on the same bills

| Measure | against Patram, one pass | against Patram, one pass + checks | against OCR rules | against OCR rules + checks |
|---|---|---|---|---|
| Fields read correctly (present) | +5.6 points [+3.7, +7.5] | +4.7 points [+2.9, +6.5] | +8.3 points [+4.2, +13.1] | +8.5 points [+4.2, +13.5] |
| Bills with every critical field correct | +50.0 points [+36.7, +63.3] | +41.7 points [+30.0, +55.0] | +26.7 points [+13.3, +40.0] | +21.7 points [+10.0, +33.3] |
| Exact line items (F1) | the same on all 60 bills | the same on all 60 bills | +44.8 points [+33.9, +55.7] | +44.8 points [+33.9, +55.7] |
| Fields accepted (present) | -6.7 points [-9.9, -4.0] | +28.7 points [+25.9, +31.3] | -6.7 points [-10.0, -3.9] | +26.1 points [+20.2, +32.2] |
| Silent errors (header fields) | -6.0 points [-7.7, -4.3] | -0.1 points; only 1 of 60 bills differ | -7.8 points [-11.6, -4.3] | no events on either side |
| Bills with an accepted item table that has an error | -1.7 points; only 1 of 60 bills differ | no events on either side | -76.7 points [-86.7, -66.7] | -33.3 points [-46.7, -21.7] |

- Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in the rows about errors, where below zero does.
- "Includes zero" means that a difference is not shown. When fewer than 6 bills differ no interval is given, because so few cannot show a difference at 95%.
