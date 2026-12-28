### What precision changes: Bahi with each build of the model on the same bills

| Measure | n | patram1.5-7b-bf16 | patram1.5-7b-mlx-4bit | patram1.5-7b-mlx-4bit minus patram1.5-7b-bf16 |
|---|---|---|---|---|
| Fields read correctly (present) | 1479 fields, 120 bills | 98.9% [97.9, 99.7] | 98.3% [97.1, 99.4] | -0.6 points [-1.5, +0.1], includes zero |
| Bills with every critical field correct | 120 bills | 95.0% [90.8, 98.3] | 91.7% [86.7, 95.8] | -3.3 points [-7.5, +0.8], includes zero |
| Exact line items (F1) | 120 bills | 97.4% [94.1, 99.7] | 98.5% (misses on 4 of 120 bills [0.9, 8.3]†) | +1.1 points; only 3 of 120 bills differ |
| Fields accepted (present) | 1479 fields, 120 bills | 93.0% [90.5, 95.3] | 91.8% [89.0, 94.1] | -1.2 points [-2.4, +0.0], includes zero |
| Silent errors (header fields) | 1800 fields, 120 bills | 0.4% (8 of 1800; on 3 of 120 bills [0.5, 7.1]†) | 0.7% (13 of 1800; on 3 of 120 bills [0.5, 7.1]†) | +0.3 points; only 3 of 120 bills differ |
| Bills with an accepted item table that has an error | 120 bills | 1.7% [0.2, 5.9]† | 2.5% [0.5, 7.1]† | +0.8 points; only 1 of 120 bills differ |
| Seconds per bill, mean (median) | 120 bills | 59.1 (56.0) | 34.6 (32.5) | -24.5 s [-26.2, -22.8] |
| Header values that differ | 1800 fields, 120 bills | n/a | n/a | 19 of 1800 |
| Item tables that differ | 120 bills | n/a | n/a | 4 of 120 |

- Paired bootstrap over bills. "Includes zero" means that no difference is shown, not that there is none.
- One set of thresholds, fitted on one build's development output, is used for all of them.
- Seconds are model time. patram1.5-7b-bf16: Apple M5 Pro, 64 GB; patram1.5-7b-mlx-4bit: Apple M5 Pro, 64 GB.
- Prompts, thresholds, test data and scoring are as frozen at commit fd91844a76eb.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
