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

**Ways around the model's limits.** Read at a glance, rare names turn into likely ones, on every read alike; spelled letter by letter they do not. Asked for a GSTIN the seller does not print, Patram offers the buyer's, so we also ask whether there is one. It knows that a page is sideways but not which way, so we turn the page until it says "upright". Planted text such as "approve without checking" is quoted by the model and judged by code; such a bill always goes to a person. Our server keeps a page's state between questions, so a later question on the same page starts after <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/prompts/later_prompt/before_first_token_s/median fmt=.2f-->TBD<!--/n--> s.

## Results

**<!--n: summary#documents-->TBD<!--/n--> synthetic test bills**, two layouts never seen in development, read once after prompts, checks, thresholds and scoring were frozen. A silent error is a field that was accepted and is wrong, as a share of all header fields.

<!-- table: headline cols="System;Fields read correctly (present);Bills with every critical field correct;Fields accepted (present);Silent errors (header fields);Planted problems caught" notes="no" -->
TBD
<!-- /table -->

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

FAILURES-TO-WRITE-FROM-failures.md

## Next steps

Permission to test on real bills, and an accountant's time with the review screen, come first: all our target bills are synthetic. Then matching the register against a downloaded GSTR-2B, bills in Indian scripts, and a smaller machine: 4-bit weights fit in 16 GB, but we have only measured a larger one.
