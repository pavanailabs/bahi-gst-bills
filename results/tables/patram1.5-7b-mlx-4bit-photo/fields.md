### Reading accuracy by field

| Field | n present | Bahi | Patram, one pass | OCR rules | n absent | Correct blank: Bahi | Correct blank: Patram, one pass | Correct blank: OCR rules |
|---|---|---|---|---|---|---|---|---|
| doc_type | 30 | 100.0% [88.4, 100.0]† | 100.0% [88.4, 100.0]† | 96.7% [82.8, 99.9]† | 0 | n/a | n/a | n/a |
| supplier_name | 30 | 96.7% [82.8, 99.9]† | 96.7% [82.8, 99.9]† | 90.0% [73.5, 97.9]† | 0 | n/a | n/a | n/a |
| supplier_gstin | 29 | 96.6% [82.2, 99.9]† | 89.7% [72.6, 97.8]† | 86.2% [68.3, 96.1]† | 1 | 0 of 1 | 0 of 1 | 1 of 1 |
| invoice_number | 29 | 100.0% [88.1, 100.0]† | 100.0% [88.1, 100.0]† | 89.7% [72.6, 97.8]† | 1 | 1 of 1 | 1 of 1 | 1 of 1 |
| invoice_date | 29 | 100.0% [88.1, 100.0]† | 100.0% [88.1, 100.0]† | 93.1% [77.2, 99.2]† | 0 | n/a | n/a | n/a |
| buyer_name | 30 | 100.0% [88.4, 100.0]† | 96.7% [82.8, 99.9]† | 80.0% [63.3, 93.3] | 0 | n/a | n/a | n/a |
| buyer_gstin | 30 | 100.0% [88.4, 100.0]† | 86.7% [69.3, 96.2]† | 76.7% [60.0, 90.0] | 0 | n/a | n/a | n/a |
| place_of_supply | 28 | 100.0% [87.7, 100.0]† | 100.0% [87.7, 100.0]† | 92.9% [76.5, 99.1]† | 2 | 2 of 2 | 2 of 2 | 2 of 2 |
| taxable_value | 24 | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 87.5% [67.6, 97.3]† | 6 | 5 of 6 | 5 of 6 | 6 of 6 |
| cgst | 12 | 100.0% [73.5, 100.0]† | 100.0% [73.5, 100.0]† | 91.7% [61.5, 99.8]† | 18 | 18 of 18 | 18 of 18 | 18 of 18 |
| sgst | 12 | 100.0% [73.5, 100.0]† | 100.0% [73.5, 100.0]† | 91.7% [61.5, 99.8]† | 18 | 18 of 18 | 18 of 18 | 18 of 18 |
| igst | 12 | 100.0% [73.5, 100.0]† | 100.0% [73.5, 100.0]† | 91.7% [61.5, 99.8]† | 18 | 18 of 18 | 18 of 18 | 17 of 18 |
| round_off | 14 | 100.0% [76.8, 100.0]† | 100.0% [76.8, 100.0]† | 92.9% [66.1, 99.8]† | 16 | 16 of 16 | 16 of 16 | 16 of 16 |
| invoice_total | 30 | 100.0% [88.4, 100.0]† | 100.0% [88.4, 100.0]† | 90.0% [73.5, 97.9]† | 0 | n/a | n/a | n/a |
| amount_in_words | 22 | 100.0% [84.6, 100.0]† | 100.0% [84.6, 100.0]† | 95.5% [77.2, 99.9]† | 8 | 8 of 8 | 8 of 8 | 8 of 8 |

- Accuracy is on fields printed and legible. Correct blanks are counted apart, on fields the page does not carry.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
