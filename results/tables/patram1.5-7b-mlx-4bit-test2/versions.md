### First version of the reader against the current one

| Bills | n | Measure | First version | Current version | Current minus first |
|---|---|---|---|---|---|
| more than one page | 40 | Fields read correctly (present) | 94.5% [91.0, 97.5] | 99.2% (misses on 2 of 40 bills [0.6, 16.9]†) | +4.7 points [+2.0, +8.1] |
| more than one page | 40 | Bills with every critical field correct | 72.5% [57.5, 85.0] | 95.0% [83.1, 99.4]† | +22.5 points [+10.0, +37.5] |
| more than one page | 40 | Exact line items (F1) | 97.9% [96.3, 99.2] | 98.1% [96.5, 99.3] | +0.1 points; only 1 of 40 bills differ |
| more than one page | 40 | Fields accepted (present) | 89.2% [83.4, 93.9] | 90.7% [85.3, 95.2] | +1.6 points [+0.4, +2.8] |
| more than one page | 40 | Silent errors (header fields) | 2.0% (12 of 600; on 4 of 40 bills [2.8, 23.7]†) | 0.0% (0 of 600; on 0 of 40 bills [0.0, 8.8]†) | -2.0 points; only 4 of 40 bills differ |
| more than one page | 40 | Bills with an accepted item table that has an error | 7.5% [1.6, 20.4]† | 5.0% [0.6, 16.9]† | -2.5 points; only 1 of 40 bills differ |
| more than one page | 40 | Values given for fields that are not printed | 0 of 93, 0 accepted | 0 of 93, 0 accepted | n/a |
| more than one page | 40 | Seconds of model time per bill, median | 57.3 | 61.0 | n/a |
| all bills | 120 | Fields read correctly (present) | 97.8% [96.5, 98.9] | 99.4% [98.9, 99.8] | +1.6 points [+0.6, +2.8] |
| all bills | 120 | Bills with every critical field correct | 86.7% [80.8, 92.5] | 94.2% [90.0, 98.3] | +7.5 points [+3.3, +12.5] |
| all bills | 120 | Exact line items (F1) | 97.7% [95.8, 99.2] | 97.8% [95.8, 99.3] | +0.1 points; only 1 of 120 bills differ |
| all bills | 120 | Fields accepted (present) | 90.8% [88.1, 93.1] | 91.3% [88.8, 93.6] | +0.5 points [+0.1, +1.0] |
| all bills | 120 | Silent errors (header fields) | 0.7% (12 of 1800; on 4 of 120 bills [0.9, 8.3]†) | 0.0% (0 of 1800; on 0 of 120 bills [0.0, 3.0]†) | -0.7 points; only 4 of 120 bills differ |
| all bills | 120 | Bills with an accepted item table that has an error | 4.2% [0.8, 8.3] | 3.3% [0.9, 8.3]† | -0.8 points; only 1 of 120 bills differ |
| all bills | 120 | Values given for fields that are not printed | 2 of 315, 0 accepted | 2 of 315, 0 accepted | n/a |
| all bills | 120 | Seconds of model time per bill, median | 36.5 | 36.5 | n/a |

- Both versions read the same bills with the same prompts, checks and thresholds. The current one searches every half of every page before it takes an amount as not printed. On one page the two are the same.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
