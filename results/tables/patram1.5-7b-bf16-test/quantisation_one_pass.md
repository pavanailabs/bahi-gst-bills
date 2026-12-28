### What precision changes: one plain Patram pass with each build, on the same bills

| Measure | patram1.5-7b-bf16 | patram1.5-7b-bf16-vllm | patram1.5-7b-mlx-4bit | patram1.5-7b-bf16-vllm minus patram1.5-7b-bf16 | patram1.5-7b-mlx-4bit minus patram1.5-7b-bf16 | patram1.5-7b-mlx-4bit minus patram1.5-7b-bf16-vllm |
|---|---|---|---|---|---|---|
| Fields read correctly (present) | 95.7% [94.0, 97.2] | 95.9% [94.3, 97.3] | 93.8% [92.1, 95.3] | +0.2 points; only 4 of 120 bills differ | -1.8 points [-3.4, -0.2] | -2.0 points [-3.6, -0.3] |
| Bills with every critical field correct | 66.7% [58.3, 75.0] | 66.7% [58.3, 75.0] | 55.0% [45.8, 63.3] | +0.0 points; only 2 of 120 bills differ | -11.7 points [-20.0, -3.3] | -11.7 points [-20.0, -3.3] |
| Exact line items (F1) | 92.6% [87.4, 96.9] | 92.2% [86.9, 96.6] | 97.5% [94.7, 99.6] | -0.4 points; only 1 of 120 bills differ | +4.8 points [+1.3, +9.2] | +5.2 points [+1.7, +9.6] |
| Silent errors (header fields) | 3.6% [2.6, 4.8] | 3.4% [2.4, 4.5] | 5.9% [4.6, 7.4] | -0.2 points; only 4 of 120 bills differ | +2.3 points [+1.4, +3.3] | +2.4 points [+1.5, +3.6] |
| Bills with an accepted item table that has an error | 9.2% [4.2, 15.0] | 10.0% [5.0, 15.8] | 5.0% [1.7, 9.2] | +0.8 points; only 1 of 120 bills differ | -4.2 points [-9.2, +0.8], includes zero | -5.0 points [-9.2, -0.8] |

- 120 bills. Paired bootstrap over bills. "Includes zero" means that no difference is shown, not that there is none.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
