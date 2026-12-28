### Reading accuracy by field

| Field | n present | Bahi | Patram, one pass | OCR rules | n absent | Correct blank: Bahi | Correct blank: Patram, one pass | Correct blank: OCR rules |
|---|---|---|---|---|---|---|---|---|
| doc_type | 120 | 100.0% [97.0, 100.0]† | 99.2% [95.4, 100.0]† | 95.8% [91.7, 99.2] | 0 | n/a | n/a | n/a |
| supplier_name | 120 | 99.2% [95.4, 100.0]† | 99.2% [95.4, 100.0]† | 80.8% [73.3, 87.5] | 0 | n/a | n/a | n/a |
| supplier_gstin | 116 | 98.3% [93.9, 99.8]† | 85.3% [78.9, 91.5] | 77.6% [69.6, 84.7] | 4 | 4 of 4 | 3 of 4 | 1 of 4 |
| invoice_number | 116 | 100.0% [96.9, 100.0]† | 98.3% [93.9, 99.8]† | 75.9% [67.9, 83.5] | 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| invoice_date | 117 | 100.0% [96.9, 100.0]† | 98.3% [94.0, 99.8]† | 91.5% [86.2, 96.4] | 0 | n/a | n/a | n/a |
| buyer_name | 120 | 97.5% [92.9, 99.5]† | 95.8% [92.5, 99.2] | 62.5% [53.3, 70.8] | 0 | n/a | n/a | n/a |
| buyer_gstin | 120 | 97.5% [92.9, 99.5]† | 80.0% [72.5, 86.7] | 66.7% [58.3, 75.0] | 0 | n/a | n/a | n/a |
| place_of_supply | 104 | 100.0% [96.5, 100.0]† | 100.0% [96.5, 100.0]† | 92.3% [86.8, 97.1] | 16 | 16 of 16 | 16 of 16 | 15 of 16 |
| taxable_value | 100 | 99.0% [94.6, 100.0]† | 98.0% [93.0, 99.8]† | 79.0% [70.9, 86.7] | 20 | 20 of 20 | 16 of 20 | 19 of 20 |
| cgst | 63 | 98.4% [91.5, 100.0]† | 96.8% [89.0, 99.6]† | 79.4% [69.1, 89.1] | 57 | 57 of 57 | 57 of 57 | 57 of 57 |
| sgst | 63 | 98.4% [91.5, 100.0]† | 98.4% [91.5, 100.0]† | 84.1% [75.0, 92.5] | 57 | 57 of 57 | 57 of 57 | 57 of 57 |
| igst | 37 | 100.0% [90.5, 100.0]† | 100.0% [90.5, 100.0]† | 73.0% [59.3, 85.7] | 83 | 83 of 83 | 82 of 83 | 83 of 83 |
| round_off | 67 | 98.5% [92.0, 100.0]† | 97.0% [89.6, 99.6]† | 76.1% [65.2, 85.9] | 53 | 53 of 53 | 51 of 53 | 53 of 53 |
| invoice_total | 120 | 100.0% [97.0, 100.0]† | 98.3% [94.1, 99.8]† | 85.8% [79.2, 91.7] | 0 | n/a | n/a | n/a |
| amount_in_words | 96 | 100.0% [96.2, 100.0]† | 100.0% [96.2, 100.0]† | 88.5% [81.8, 94.6] | 24 | 24 of 24 | 24 of 24 | 24 of 24 |

- Accuracy is on fields printed and legible. Correct blanks are counted apart, on fields the page does not carry.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
