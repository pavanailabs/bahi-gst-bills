### indian_gst: reading accuracy on 100 documents

| System | Text read correctly, all fields | of these, the product keeps no value | of these, it keeps another value | Text: supplier_name | Text: supplier_gstin | Text: invoice_number | Text: invoice_date | Text: buyer_name | Text: buyer_gstin | Text: place_of_supply | Text: taxable_value | Text: cgst | Text: sgst | Text: igst | Text: round_off | Text: invoice_total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 96.0% [94.8, 97.0] | 0 | 0 | 98.0% [93.0, 99.8]† | 86.0% [79.0, 92.0] | 99.0% [94.6, 100.0]† | 100.0% [96.4, 100.0]† | 90.0% [84.0, 95.0] | 78.7% [70.0, 87.0] | 100.0% [96.4, 100.0]† | 100.0% [96.4, 100.0]† | 100.0% [94.8, 100.0]† | 100.0% [94.8, 100.0]† | 100.0% [88.8, 100.0]† | 100.0% [96.4, 100.0]† | 100.0% [96.4, 100.0]† |
| Patram, one pass, accept all | 95.0% [93.6, 96.3] | 0 | 0 | 98.0% [93.0, 99.8]† | 79.0% [71.0, 87.0] | 99.0% [94.6, 100.0]† | 100.0% [96.4, 100.0]† | 99.0% [94.6, 100.0]† | 67.0% [57.3, 76.3] | 100.0% [96.4, 100.0]† | 100.0% [96.4, 100.0]† | 100.0% [94.8, 100.0]† | 100.0% [94.8, 100.0]† | 96.8% [83.3, 99.9]† | 99.0% [94.6, 100.0]† | 100.0% [96.4, 100.0]† |
| Tesseract + rules, accept all | 84.9% [81.0, 88.6] | 0 | 0 | 75.0% [67.0, 83.0] | 74.0% [66.0, 82.0] | 76.0% [68.0, 84.0] | 90.0% [84.0, 95.0] | 88.0% [81.0, 94.0] | 79.8% [71.3, 87.5] | 93.0% [88.0, 97.0] | 86.0% [79.0, 93.0] | 92.8% [85.9, 98.5] | 88.4% [80.3, 95.5] | 83.9% [69.6, 96.0] | 86.0% [79.0, 92.0] | 93.0% [88.0, 98.0] |

- Text and label are compared in the benchmark's own number format. The product reads amounts as Indian bills print them, so a foreign amount can be read correctly and still give no value, or a wrong one: "50.000" is fifty rupees to it. The table of what was accepted judges the value it keeps.
- Labelled values: supplier_name 100, supplier_gstin 100, invoice_number 100, invoice_date 100, buyer_name 100, buyer_gstin 94, place_of_supply 100, taxable_value 100, cgst 69, sgst 69, igst 31, round_off 100, invoice_total 100. Fields without a label are not scored.
- Fields the page is known not to carry, left blank: Bahi 130 of 137; Patram, one pass 126 of 137; OCR rules 137 of 137.
- The two "+ checks" baselines read the same text. The checks can only pick another of their own readings, or mend a character that a GSTIN cannot hold; the headline has their numbers.
- Source: https://huggingface.co/datasets/Divya52/indian-gst-invoices (CC BY 4.0). Synthetic GST tax invoices from another author's generator, 4 layouts, clean, scanned and photographed renders. No legibility labels. Amount in words is printed on A4 layouts but not labelled, so not scored.
- OCR engine: tesseract-5.5.3.
- Prompts, thresholds, test data and scoring are as frozen at commit fd91844a76eb.
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
