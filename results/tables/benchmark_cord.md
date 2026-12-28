### cord: reading accuracy on 100 documents

| System | Text read correctly, all fields | of these, the product keeps no value | of these, it keeps another value | Text: taxable_value | Text: invoice_total |
|---|---|---|---|---|---|
| Bahi (Patram + checks) | 92.2% [87.2, 96.6] | 2 | 32 | 95.2% [76.2, 99.9]† | 91.6% [85.4, 96.8] |
| Patram, one pass, accept all | 91.4% [86.1, 96.3] | 7 | 29 | 90.5% [69.6, 98.8]† | 91.6% [85.6, 96.8] |
| Tesseract + rules, accept all | 28.4% [20.3, 37.4] | 0 | 11 | 19.0% [5.4, 41.9]† | 30.5% [21.1, 40.2] |

- Text and label are compared in the benchmark's own number format. The product reads amounts as Indian bills print them, so a foreign amount can be read correctly and still give no value, or a wrong one: "50.000" is fifty rupees to it. The table of what was accepted judges the value it keeps.
- Labelled values: taxable_value 21, invoice_total 95. Fields without a label are not scored.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Source: https://github.com/clovaai/cord (CC BY 4.0). Apply normalise to the prediction's raw text, not its value: the Indian normaliser reads '50.000' as 50. A line's taxable_amount is the printed line price, which may include tax.
- OCR engine: tesseract-5.5.3.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
