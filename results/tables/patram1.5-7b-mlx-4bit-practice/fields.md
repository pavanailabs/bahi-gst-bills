### Reading accuracy by field

| Field | n present | Bahi | Patram, one pass | OCR rules | n absent | Correct blank: Bahi | Correct blank: Patram, one pass | Correct blank: OCR rules |
|---|---|---|---|---|---|---|---|---|
| doc_type | 24 | 100.0% [85.8, 100.0]† | 95.8% [78.9, 99.9]† | 91.7% [73.0, 99.0]† | 0 | n/a | n/a | n/a |
| supplier_name | 24 | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 83.3% [62.6, 95.3]† | 0 | n/a | n/a | n/a |
| supplier_gstin | 23 | 95.7% [78.1, 99.9]† | 65.2% [43.5, 83.3] | 87.0% [66.4, 97.2]† | 1 | 1 of 1 | 1 of 1 | 0 of 1 |
| invoice_number | 24 | 100.0% [85.8, 100.0]† | 91.7% [73.0, 99.0]† | 83.3% [62.6, 95.3]† | 0 | n/a | n/a | n/a |
| invoice_date | 23 | 100.0% [85.2, 100.0]† | 95.7% [78.1, 99.9]† | 95.7% [78.1, 99.9]† | 1 | 1 of 1 | 1 of 1 | 1 of 1 |
| buyer_name | 24 | 87.5% [67.6, 97.3]† | 95.8% [78.9, 99.9]† | 83.3% [62.6, 95.3]† | 0 | n/a | n/a | n/a |
| buyer_gstin | 24 | 100.0% [85.8, 100.0]† | 66.7% [50.0, 83.3] | 66.7% [49.9, 83.3] | 0 | n/a | n/a | n/a |
| place_of_supply | 19 | 100.0% [82.4, 100.0]† | 94.7% [74.0, 99.9]† | 94.7% [74.0, 99.9]† | 5 | 5 of 5 | 5 of 5 | 5 of 5 |
| taxable_value | 23 | 100.0% [85.2, 100.0]† | 95.7% [78.1, 99.9]† | 82.6% [61.2, 95.0]† | 1 | 1 of 1 | 1 of 1 | 1 of 1 |
| cgst | 12 | 100.0% [73.5, 100.0]† | 91.7% [61.5, 99.8]† | 83.3% [51.6, 97.9]† | 12 | 12 of 12 | 12 of 12 | 12 of 12 |
| sgst | 12 | 100.0% [73.5, 100.0]† | 91.7% [61.5, 99.8]† | 83.3% [51.6, 97.9]† | 12 | 12 of 12 | 12 of 12 | 12 of 12 |
| igst | 11 | 100.0% [71.5, 100.0]† | 100.0% [71.5, 100.0]† | 90.9% [58.7, 99.8]† | 13 | 13 of 13 | 13 of 13 | 13 of 13 |
| round_off | 16 | 100.0% [79.4, 100.0]† | 93.8% [69.8, 99.8]† | 56.2% [33.3, 80.0] | 8 | 8 of 8 | 4 of 8 | 8 of 8 |
| invoice_total | 24 | 100.0% [85.8, 100.0]† | 95.8% [78.9, 99.9]† | 95.8% [78.9, 99.9]† | 0 | n/a | n/a | n/a |
| amount_in_words | 24 | 100.0% [85.8, 100.0]† | 95.8% [78.9, 99.9]† | 95.8% [78.9, 99.9]† | 0 | n/a | n/a | n/a |

- Accuracy is on fields printed and legible. Correct blanks are counted apart, on fields the page does not carry.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
