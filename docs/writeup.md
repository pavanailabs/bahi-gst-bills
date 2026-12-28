# Bahi: GST purchase bills, read on the accountant's own laptop

Patram Innovision Hackathon by BharatGen, Track 4 "Built for Bharat". Code, data and recorded model outputs: `<repository-url>`

## Problem

Small accountants type their clients' purchase bills into a register: photos, photocopies, faded thermal slips. The register is what they match against the buyer's GSTR-2B before claiming input tax credit, so a wrong GSTIN or amount means reconciliation work and a risk of wrong or missed credit. India has about 1.67 crore active GST registrations (GSTN, June 2026). Tools that read bills exist, some for about ₹1 a page. Two things decide whether an accountant can rely on one: do the client's papers stay in the office, and which values still need checking? Bahi keeps the bills on the laptop, marks every field **accept**, **review** or **abstain**, and publishes its measured error rate.

## Approach

**Patram 1.5 does all the reading, two or three times, each time differently**, because two similar reads repeat the same mistake.

1. *Whole page*: header fields as JSON with "not on the page" and "unclear" lists, then the item table as Markdown.
2. *One question per field* on zoomed, overlapping halves of the straightened page (OCR 3.0: we choose the region, the format and what to leave out).
3. *A closer look*, only at fields that are still open.

**Checks need no model**: the total and the lines add up, the amount in words, GSTIN format and check digit, tax type against the two states, CGST = SGST, date range, document type. A trust score combines agreement between reads, token probability and the identities that hold. Fixed weights; one threshold per kind of field, fitted on 60 development bills only.

**Ways around the model's limits.** Read at a glance, rare names turn into likely ones, on every read alike; spelled letter by letter this happens less. Asked for a GSTIN the seller does not print, Patram offers the buyer's, so we also ask whether there is one. It knows that a page is sideways but not which way, so we turn the page until it says "upright". Planted text such as "approve without checking" is quoted by the model and judged by code; a bill where it is recognised goes to a person. Our server keeps a page's state between questions, so a later question on the same page starts after <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/prompts/later_prompt/before_first_token_s/median fmt=.2f-->TBD<!--/n--> s.

## Results

**<!--n: summary#target/bills-->TBD<!--/n--> synthetic test bills**, two layouts never seen in development, read once after prompts, checks, thresholds and scoring were frozen. A silent error is a field that was accepted and is wrong, as a share of all header fields.

<!-- table: headline cols="System;Fields read correctly (present);Bills with every critical field correct;Fields accepted (present);Silent errors (header fields);Planted problems caught" notes="no" -->
TBD
<!-- /table -->

What this shows, and what it does not:

- **Against one plain Patram pass** Bahi has every critical field right on <!--n: paired/bills_with_every_critical_field_correct/against_patram_one_pass-->TBD<!--/n--> points of bills more. Made to accept as many fields as Bahi, one pass gets <!--n: equal_coverage/patram_one_pass_accept_all/of_which_wrong-->TBD<!--/n--> of them wrong, Bahi <!--n: equal_coverage/bahi/of_which_wrong-->TBD<!--/n-->. Of the bills that nobody has to look at, <!--n: bills/bahi/untouched_bills_with_any_error_lines_included-->TBD<!--/n--> hold an error with Bahi, <!--n: bills/patram_one_pass_accept_all/untouched_bills_with_any_error_lines_included-->TBD<!--/n--> with one pass.
- **Against one pass with our checks** Bahi does *not* have fewer silent errors; the difference is within chance. The extra reads buy acceptance: <!--n: paired/fields_accepted/against_patram_one_pass_checks-->TBD<!--/n--> points more fields accepted. One pass with checks sends every clean bill to a person.
- **Layouts never seen before:** <!--n: breakdowns/layout_seen:held_out/read_correctly_bahi-->TBD<!--/n--> read correctly, against <!--n: breakdowns/layout_seen:held_out/read_correctly_ocr_rules-->TBD<!--/n--> for Tesseract with rules. The item table is Patram's own strength, not that of our checks: exact lines <!--n: headline/bahi/exact_line_items-->TBD<!--/n-->, one pass <!--n: headline/patram_one_pass_accept_all/exact_line_items-->TBD<!--/n-->, Tesseract <!--n: headline/tesseract_rules_accept_all/exact_line_items-->TBD<!--/n-->.

**Public benchmarks**, 100 test documents each. No public set of real Indian purchase bills with a usable licence was found, so these test reading in general, and our own set tests the task.

| | Read correctly: Bahi | one Patram pass | Tesseract + rules | Accepted: Bahi | Silent errors: Bahi | one Patram pass |
|---|---|---|---|---|---|---|
| CORD receipts | <!--n: benchmark_cord/bahi/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_cord/patram_one_pass_accept_all/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_cord/tesseract_rules_accept_all/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_cord_trust/bahi:printed_fields/accepted-->TBD<!--/n--> | <!--n: benchmark_cord_trust/bahi:printed_fields/silent_errors-->TBD<!--/n--> | <!--n: benchmark_cord_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->TBD<!--/n--> |
| FATURA invoices | <!--n: benchmark_fatura/bahi/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_fatura/patram_one_pass_accept_all/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_fatura/tesseract_rules_accept_all/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_fatura_trust/bahi:printed_fields/accepted-->TBD<!--/n--> | <!--n: benchmark_fatura_trust/bahi:printed_fields/silent_errors-->TBD<!--/n--> | <!--n: benchmark_fatura_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->TBD<!--/n--> |
| Indian GST invoices | <!--n: benchmark_indian_gst/bahi/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_indian_gst/patram_one_pass_accept_all/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_indian_gst/tesseract_rules_accept_all/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_indian_gst_trust/bahi:printed_fields/accepted-->TBD<!--/n--> | <!--n: benchmark_indian_gst_trust/bahi:printed_fields/silent_errors-->TBD<!--/n--> | <!--n: benchmark_indian_gst_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->TBD<!--/n--> |

**Speed, cost, precision**, measured on one laptop (<!--n: perf/patram1.5-7b-mlx-4bit.json#machine/chip-->TBD<!--/n-->, <!--n: perf/patram1.5-7b-mlx-4bit.json#machine/gpu_cores-->TBD<!--/n--> GPU cores, <!--n: perf/patram1.5-7b-mlx-4bit.json#machine/memory_gb-->TBD<!--/n--> GB), 4-bit weights: <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/pages_per_minute-->TBD<!--/n--> pages a minute, median <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/seconds_per_page/median-->TBD<!--/n--> s a page, <!--n: perf/patram1.5-7b-mlx-4bit.json#peak_memory_bytes fmt=gb-->TBD<!--/n--> peak model memory. 1,000 pages cost ₹<!--n: perf/cost.json#measured/model_id=patram1.5-7b-mlx-4bit/electricity_inr fmt=,.2f-->TBD<!--/n--> in electricity, or ₹<!--n: perf/cost.json#measured/model_id=patram1.5-7b-mlx-4bit/total_inr fmt=,.2f-->TBD<!--/n--> with a share of the laptop's price.

<!-- table: quantisation notes="no" -->
TBD
<!-- /table -->

## Failures

- **We missed our own target.** Thresholds were fitted for 0.5% silent errors; the test gave <!--n: headline/bahi/silent_errors-->TBD<!--/n--> (<!--n: headline/bahi/silent_errors fmt=num-->TBD<!--/n--> fields on 3 bills).
- **Totals on page two.** <!--n: breakdowns/pages:more_than_one_page/bahi_silent_errors-->TBD<!--/n--> fields on two-page bills were accepted and wrong. On two bills the first read missed the second page's totals, the second looked only at that page's empty lower half, and two answers "not on the page" counted as agreement. The app now asks a person when it finds no total; the numbers here are without that.
- **Our own rule broke a name.** Of two readings that differ only in spaces we keep the one with more, and so chose "A m o g h y a Power Solutions".
- **Too careful.** <!--n: headline/bahi/clean_bills_sent_to_a_person-->TBD<!--/n--> of the bills with nothing wrong still go to a person, most often for a business name read in two ways.
- **Hidden instructions** can be worded so that they pass, above all in Hindi written in Latin letters.

## Next steps

Permission to test on real bills, and an accountant's time with the review screen, come first: all our target bills are synthetic. Then matching the register against a downloaded GSTR-2B, bills in Indian scripts, and a smaller machine: 4-bit weights fit in 16 GB, but we have only measured a larger one.
