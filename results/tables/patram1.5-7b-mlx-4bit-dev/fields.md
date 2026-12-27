### Reading accuracy by field

| Field | n present | Bahi | Patram, one pass | OCR rules | n absent | Correct blank: Bahi | Correct blank: Patram, one pass | Correct blank: OCR rules |
|---|---|---|---|---|---|---|---|---|
| doc_type | 60 | 100.0% [94.0, 100.0]† | 100.0% [94.0, 100.0]† | 96.7% [88.5, 99.6]† | 0 | n/a | n/a | n/a |
| supplier_name | 60 | 100.0% [94.0, 100.0]† | 93.3% [83.8, 98.2]† | 96.7% [88.5, 99.6]† | 0 | n/a | n/a | n/a |
| supplier_gstin | 57 | 98.2% [90.6, 100.0]† | 68.4% [56.1, 80.7] | 89.5% [81.4, 96.6] | 2 | 2 of 2 | 0 of 2 | 2 of 2 |
| invoice_number | 59 | 100.0% [93.9, 100.0]† | 98.3% [90.9, 100.0]† | 88.1% [79.7, 95.0] | 1 | 1 of 1 | 1 of 1 | 1 of 1 |
| invoice_date | 58 | 100.0% [93.8, 100.0]† | 100.0% [93.8, 100.0]† | 96.6% [88.1, 99.6]† | 1 | 1 of 1 | 1 of 1 | 1 of 1 |
| buyer_name | 60 | 95.0% [86.1, 99.0]† | 93.3% [83.8, 98.2]† | 88.3% [80.0, 95.0] | 0 | n/a | n/a | n/a |
| buyer_gstin | 60 | 96.7% [88.5, 99.6]† | 71.7% [60.0, 83.3] | 86.7% [78.3, 95.0] | 0 | n/a | n/a | n/a |
| place_of_supply | 48 | 100.0% [92.6, 100.0]† | 100.0% [92.6, 100.0]† | 91.7% [80.0, 97.7]† | 12 | 12 of 12 | 12 of 12 | 12 of 12 |
| taxable_value | 47 | 100.0% [92.5, 100.0]† | 100.0% [92.5, 100.0]† | 87.2% [76.7, 95.8] | 13 | 13 of 13 | 11 of 13 | 12 of 13 |
| cgst | 34 | 100.0% [89.7, 100.0]† | 100.0% [89.7, 100.0]† | 91.2% [76.3, 98.1]† | 26 | 26 of 26 | 26 of 26 | 26 of 26 |
| sgst | 34 | 100.0% [89.7, 100.0]† | 100.0% [89.7, 100.0]† | 91.2% [76.3, 98.1]† | 26 | 26 of 26 | 26 of 26 | 26 of 26 |
| igst | 13 | 100.0% [75.3, 100.0]† | 92.3% [64.0, 99.8]† | 76.9% [46.2, 95.0]† | 47 | 47 of 47 | 45 of 47 | 47 of 47 |
| round_off | 37 | 97.3% [85.8, 99.9]† | 91.9% [78.1, 98.3]† | 75.7% [61.1, 88.6] | 23 | 23 of 23 | 22 of 23 | 23 of 23 |
| invoice_total | 60 | 100.0% [94.0, 100.0]† | 100.0% [94.0, 100.0]† | 91.7% [83.3, 98.3] | 0 | n/a | n/a | n/a |
| amount_in_words | 44 | 97.7% [88.0, 99.9]† | 97.7% [88.0, 99.9]† | 95.5% [84.5, 99.4]† | 16 | 16 of 16 | 16 of 16 | 16 of 16 |

- Accuracy is on fields printed and legible. Correct blanks are counted apart, on fields the page does not carry.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
