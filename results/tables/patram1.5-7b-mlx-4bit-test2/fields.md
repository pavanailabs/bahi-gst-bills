### Reading accuracy by field

| Field | n present | Bahi | Patram, one pass | OCR rules | n absent | Correct blank: Bahi | Correct blank: Patram, one pass | Correct blank: OCR rules |
|---|---|---|---|---|---|---|---|---|
| doc_type | 120 | 100.0% [97.0, 100.0]† | 100.0% [97.0, 100.0]† | 97.5% [92.9, 99.5]† | 0 | n/a | n/a | n/a |
| supplier_name | 120 | 100.0% [97.0, 100.0]† | 95.0% [90.8, 98.3] | 80.8% [73.3, 87.5] | 0 | n/a | n/a | n/a |
| supplier_gstin | 116 | 99.1% [95.3, 100.0]† | 78.4% [70.8, 86.0] | 78.4% [70.7, 85.5] | 3 | 3 of 3 | 3 of 3 | 2 of 3 |
| invoice_number | 119 | 99.2% [95.4, 100.0]† | 96.6% [91.6, 99.1]† | 80.7% [73.3, 87.4] | 0 | n/a | n/a | n/a |
| invoice_date | 117 | 99.1% [95.3, 100.0]† | 98.3% [94.0, 99.8]† | 93.2% [88.1, 97.4] | 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| buyer_name | 120 | 97.5% [92.9, 99.5]† | 92.5% [87.5, 96.7] | 68.3% [60.0, 76.7] | 0 | n/a | n/a | n/a |
| buyer_gstin | 119 | 97.5% [92.8, 99.5]† | 71.4% [63.0, 79.2] | 71.4% [63.9, 79.0] | 0 | n/a | n/a | n/a |
| place_of_supply | 93 | 100.0% [96.1, 100.0]† | 100.0% [96.1, 100.0]† | 95.7% [89.4, 98.8]† | 27 | 27 of 27 | 27 of 27 | 27 of 27 |
| taxable_value | 105 | 100.0% [96.5, 100.0]† | 96.2% [90.5, 99.0]† | 84.8% [77.9, 91.1] | 15 | 13 of 15 | 10 of 15 | 15 of 15 |
| cgst | 65 | 100.0% [94.5, 100.0]† | 95.4% [87.1, 99.0]† | 75.4% [64.1, 85.9] | 55 | 55 of 55 | 54 of 55 | 55 of 55 |
| sgst | 65 | 100.0% [94.5, 100.0]† | 92.3% [85.3, 98.4] | 76.9% [66.0, 86.8] | 55 | 55 of 55 | 55 of 55 | 55 of 55 |
| igst | 40 | 100.0% [91.2, 100.0]† | 95.0% [83.1, 99.4]† | 75.0% [60.5, 87.9] | 80 | 80 of 80 | 78 of 80 | 80 of 80 |
| round_off | 68 | 100.0% [94.7, 100.0]† | 89.7% [81.4, 96.2] | 72.1% [60.9, 82.4] | 52 | 52 of 52 | 45 of 52 | 52 of 52 |
| invoice_total | 120 | 100.0% [97.0, 100.0]† | 98.3% [94.1, 99.8]† | 90.8% [85.8, 95.8] | 0 | n/a | n/a | n/a |
| amount_in_words | 95 | 100.0% [96.2, 100.0]† | 97.9% [92.6, 99.7]† | 90.5% [84.1, 96.0] | 25 | 25 of 25 | 25 of 25 | 25 of 25 |

- Accuracy is on fields printed and legible. Correct blanks are counted apart, on fields the page does not carry.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
