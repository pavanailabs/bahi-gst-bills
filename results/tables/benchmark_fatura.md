### fatura: reading accuracy on 100 documents

| System | Text read correctly, all fields | of these, the product keeps no value | of these, it keeps another value | Text: supplier_name | Text: supplier_gstin | Text: invoice_number | Text: invoice_date | Text: buyer_name | Text: buyer_gstin | Text: taxable_value | Text: invoice_total | Text: amount_in_words |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 94.1% [91.6, 96.2] | 77 | 6 | 90.6% [82.5, 97.0] | 40.0% [12.2, 73.8]† | 100.0% [95.8, 100.0]† | 100.0% [96.2, 100.0]† | 96.2% [89.3, 99.2]† | 57.1% [18.4, 90.1]† | 98.0% [89.4, 99.9]† | 97.4% [90.9, 99.7]† | 76.9% [62.9, 88.9] |
| Patram, one pass, accept all | 96.1% [93.9, 97.8] | 123 | 0 | 98.4% [91.6, 100.0]† | 70.0% [34.8, 93.3]† | 98.9% [93.8, 100.0]† | 99.0% [94.3, 100.0]† | 97.5% [91.2, 99.7]† | 71.4% [29.0, 96.3]† | 98.0% [89.4, 99.9]† | 100.0% [95.3, 100.0]† | 76.9% [62.9, 88.9] |
| Tesseract + rules, accept all | 66.6% [62.9, 70.5] | 17 | 0 | 73.4% [62.0, 84.1] | 20.0% [2.5, 55.6]† | 70.1% [60.0, 79.8] | 99.0% [94.3, 100.0]† | 58.2% [47.5, 68.4] | 0.0% [0.0, 41.0]† | 0.0% [0.0, 7.1]† | 92.2% [85.5, 97.5] | 43.6% [28.2, 59.4] |

- Text and label are compared in the benchmark's own number format. The product reads amounts as Indian bills print them, so a foreign amount can be read correctly and still give no value, or a wrong one: "50.000" is fifty rupees to it. The table of what was accepted judges the value it keeps.
- Labelled values: supplier_name 64, supplier_gstin 10, invoice_number 87, invoice_date 96, buyer_name 79, buyer_gstin 7, taxable_value 50, invoice_total 77, amount_in_words 39. Fields without a label are not scored.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Source: https://zenodo.org/records/10371464 (CC BY 4.0). Apply normalise to the prediction's raw text, not its value. Synthetic, templated, not Indian GST; replaces SROIE, whose licence we could not confirm from the organisers. Use it for reading accuracy only: its printed amounts mostly do not add up, so checks should flag many pages.
- OCR engine: tesseract-5.5.3.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
