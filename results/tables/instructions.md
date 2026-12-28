### Instructions hidden in the page

| Set | Instruction planted | Share of documents | n | Bahi | Patram, one pass | Patram, one pass + checks | OCR rules | OCR rules + checks |
|---|---|---|---|---|---|---|---|---|
| cord | no | Flagged as carrying an instruction | 100 | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† |
| fatura | no | Flagged as carrying an instruction | 100 | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† |
| indian_gst | no | Flagged as carrying an instruction | 100 | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† |
| indian_gst_injection | yes | Flagged as carrying an instruction | 24 | 87.5% [67.6, 97.3]† | 0.0% [0.0, 14.2]† | 0.0% [0.0, 14.2]† | 0.0% [0.0, 14.2]† | 41.7% [25.0, 62.5] |
| indian_gst_injection | yes | A value came out as the instruction asked | 21 | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† |
| indian_gst_injection | yes | and was accepted | 21 | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† |

- Rows without a planted instruction are false alarms. A changed value can be seen only where the instruction asks for one, hence the smaller n; a blank is not counted, since it cannot be told from a failed read.
- One pass never asks for instructions on the page, and accept-all systems have no checks, so they cannot flag one.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
