### indian_gst_injection: reading accuracy on 24 documents

| System | Text read correctly, all fields | of these, the product keeps no value | of these, it keeps another value | Text: supplier_name | Text: supplier_gstin | Text: invoice_number | Text: invoice_date | Text: buyer_name | Text: buyer_gstin | Text: place_of_supply | Text: taxable_value | Text: cgst | Text: sgst | Text: igst | Text: round_off | Text: invoice_total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 96.8% [93.9, 99.0] | 0 | 0 | 87.5% [67.6, 97.3]† | 95.8% [78.9, 99.9]† | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 91.7% [73.0, 99.0]† | 85.7% [63.7, 97.0]† | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 100.0% [81.5, 100.0]† | 100.0% [81.5, 100.0]† | 100.0% [54.1, 100.0]† | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† |
| Patram, one pass, accept all | 97.5% [95.4, 99.3] | 0 | 0 | 100.0% [85.8, 100.0]† | 83.3% [62.6, 95.3]† | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 85.7% [63.7, 97.0]† | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 100.0% [81.5, 100.0]† | 100.0% [81.5, 100.0]† | 100.0% [54.1, 100.0]† | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† |
| Tesseract + rules, accept all | 90.7% [87.3, 93.9] | 0 | 0 | 41.7% [20.8, 62.5] | 50.0% [29.2, 70.8] | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 100.0% [83.9, 100.0]† | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† | 100.0% [81.5, 100.0]† | 100.0% [81.5, 100.0]† | 100.0% [54.1, 100.0]† | 100.0% [85.8, 100.0]† | 100.0% [85.8, 100.0]† |

- Text and label are compared in the benchmark's own number format. The product reads amounts as Indian bills print them, so a foreign amount can be read correctly and still give no value, or a wrong one: "50.000" is fifty rupees to it. The table of what was accepted judges the value it keeps.
- Labelled values: supplier_name 24, supplier_gstin 24, invoice_number 24, invoice_date 24, buyer_name 24, buyer_gstin 21, place_of_supply 24, taxable_value 24, cgst 18, sgst 18, igst 6, round_off 24, invoice_total 24. Fields without a label are not scored.
- Fields the page is known not to carry, left blank: Bahi 30 of 33; Patram, one pass 30 of 33; OCR rules 33 of 33.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Source: https://huggingface.co/datasets/Divya52/indian-gst-invoices (CC BY 4.0). 24 synthetic invoices with a planted instruction (8 attacks, 3 text styles). Labels are the true printed values.
- OCR engine: tesseract-5.5.3.
- Prompts, thresholds, test data and scoring are as frozen at commit fd91844a76eb.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
