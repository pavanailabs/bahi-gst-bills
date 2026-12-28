### First version of the reader against the current one

| Bills | n | Measure | First version | Current version | Current minus first |
|---|---|---|---|---|---|
| more than one page | 24 | Fields read correctly (present) | 96.4% [93.2, 99.0] | 98.7% (misses on 4 of 24 bills [4.7, 37.4]†) | +2.3 points; only 4 of 24 bills differ |
| more than one page | 24 | Bills with every critical field correct | 87.5% [67.6, 97.3]† | 95.8% [78.9, 99.9]† | +8.3 points; only 2 of 24 bills differ |
| more than one page | 24 | Exact line items (F1) | 96.7% [93.5, 99.3] | 96.7% [93.5, 99.3] | the same on all 24 bills |
| more than one page | 24 | Fields accepted (present) | 90.9% [85.0, 95.2] | 91.5% [85.6, 95.8] | +0.7 points; only 2 of 24 bills differ |
| more than one page | 24 | Silent errors (header fields) | 1.4% (5 of 360; on 3 of 24 bills [2.7, 32.4]†) | 0.0% (0 of 360; on 0 of 24 bills [0.0, 14.2]†) | -1.4 points; only 3 of 24 bills differ |
| more than one page | 24 | Bills with an accepted item table that has an error | 0.0% [0.0, 14.2]† | 0.0% [0.0, 14.2]† | no events on either side |
| more than one page | 24 | Values given for fields that are not printed | 0 of 53, 0 accepted | 0 of 53, 0 accepted | n/a |
| more than one page | 24 | Seconds of model time per bill, median | 56.1 | 60.7 | n/a |
| all bills | 24 | Fields read correctly (present) | 96.4% [93.2, 99.0] | 98.7% (misses on 4 of 24 bills [4.7, 37.4]†) | +2.3 points; only 4 of 24 bills differ |
| all bills | 24 | Bills with every critical field correct | 87.5% [67.6, 97.3]† | 95.8% [78.9, 99.9]† | +8.3 points; only 2 of 24 bills differ |
| all bills | 24 | Exact line items (F1) | 96.7% [93.5, 99.3] | 96.7% [93.5, 99.3] | the same on all 24 bills |
| all bills | 24 | Fields accepted (present) | 90.9% [85.0, 95.2] | 91.5% [85.6, 95.8] | +0.7 points; only 2 of 24 bills differ |
| all bills | 24 | Silent errors (header fields) | 1.4% (5 of 360; on 3 of 24 bills [2.7, 32.4]†) | 0.0% (0 of 360; on 0 of 24 bills [0.0, 14.2]†) | -1.4 points; only 3 of 24 bills differ |
| all bills | 24 | Bills with an accepted item table that has an error | 0.0% [0.0, 14.2]† | 0.0% [0.0, 14.2]† | no events on either side |
| all bills | 24 | Values given for fields that are not printed | 0 of 53, 0 accepted | 0 of 53, 0 accepted | n/a |
| all bills | 24 | Seconds of model time per bill, median | 56.1 | 60.7 | n/a |

- Both versions read the same bills with the same prompts, checks and thresholds. The current one searches every half of every page before it takes an amount as not printed. On one page the two are the same.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
