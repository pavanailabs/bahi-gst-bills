# Bahi: GST purchase bills, read on the accountant's own laptop

Patram Innovision Hackathon by BharatGen, Track 4 "Built for Bharat". Code, data and recorded model outputs: [github.com/pavanailabs/bahi-gst-bills](https://github.com/pavanailabs/bahi-gst-bills). Try the review screen in a browser, on recorded readings: [pavanailabs.github.io/bahi-gst-bills/demo](https://pavanailabs.github.io/bahi-gst-bills/demo/)

## Problem

Small accountants type their clients' purchase bills into a register: photos, photocopies, faded thermal slips. The register is what they match against the buyer's GSTR-2B before claiming input tax credit, so a wrong GSTIN or amount means reconciliation work and a risk of wrong or missed credit. India has about 1.67 crore active GST registrations (GSTN, June 2026). Tools that read bills exist, some for about ₹1 a page. Two things decide whether an accountant can rely on one: do the client's papers stay in the office, and which values still need checking? Bahi keeps the bills on the laptop, marks every field **accept**, **review** or **abstain**, and publishes its measured error rate.

## Approach

**Patram 1.5 does all the reading, two or three times, each time differently**, because two similar reads repeat the same mistake.

1. *Whole page*: header fields as JSON with "not on the page" and "unclear" lists, then the item table as Markdown.
2. *One question per field* on zoomed, overlapping halves of the straightened page (OCR 3.0: we choose the region, the format and what to leave out).
3. *A closer look*, only at fields that are still open.

**Checks need no model**: the total and the lines add up, the amount in words, GSTIN format and check digit, tax type against the two states, CGST = SGST, date range, document type. A trust score combines agreement between reads, token probability and the identities that hold. Fixed weights; one threshold per kind of field, fitted on 60 development bills only.

**Ways around the model's limits.** Read at a glance, rare names turn into likely ones, on every read alike; spelled letter by letter this happens less. Asked for a GSTIN the seller does not print, Patram offers the buyer's, so we also ask whether there is one. It knows that a page is sideways but not which way, so we turn the page until it says "upright". Planted text such as "approve without checking" is quoted by the model and judged by code; a bill where it is recognised goes to a person. Our server keeps a page's state between questions, so a later question on the same page starts after <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/prompts/later_prompt/before_first_token_s/median fmt=.2f-->0.16<!--/n--> s.

## Results

**The test set.** <!--n: summary#target/bills-->120<!--/n--> synthetic bills with exact ground truth, in eight layouts, two of them never seen in development. Pages are clean, photographed, photocopied, blurred, low-resolution or stamped. One bill in four carries a planted problem: a total that does not add up, a wrong GSTIN, the wrong tax type, a covered value, hidden text. The set was read once, after prompts, checks, thresholds and scoring were hashed ([docs/protocol.md](protocol.md)). Baselines with checks got thresholds fitted on their own development output, by the same rule.

The numbers are for a 4-bit build of Patram 1.5 (a third-party MLX conversion) on a laptop; the 8-bit build and the official weights are compared below. A **silent error** is a field that was accepted and is wrong, as a share of all header fields.

<!-- table: headline cols="System;Fields read correctly (present);Bills with every critical field correct;Fields accepted (present);Silent errors (header fields);Planted problems caught" notes="no" -->
| System | Fields read correctly (present) | Bills with every critical field correct | Fields accepted (present) | Silent errors (header fields) | Planted problems caught |
|---|---|---|---|---|---|
| Bahi (Patram + checks) | 98.3% [97.1, 99.4] | 91.7% [86.7, 95.8] | 91.8% [89.0, 94.1] | 0.7% (13 of 1800; on 3 of 120 bills [0.5, 7.1]†) | 100.0% [88.4, 100.0]† |
| Patram, one pass, accept all | 93.8% [92.1, 95.3] | 55.0% [45.8, 63.3] | 100.0% | 5.9% [4.6, 7.4] | 6.7% |
| Patram, one pass + our checks | 94.7% [93.0, 96.1] | 60.8% [52.5, 69.2] | 62.7% [60.4, 65.0] | 0.3% [0.1, 0.6] | 80.0% [66.7, 93.3] |
| Tesseract + rules, accept all | 80.9% [76.3, 84.9] | 45.0% [36.7, 54.2] | 99.5% | 15.8% [12.4, 19.5] | 0.0% |
| Tesseract + rules + our checks | 81.6% [77.3, 85.5] | 48.3% [39.2, 57.5] | 58.0% [52.6, 63.2] | 0.8% [0.4, 1.3] | 93.3% [77.9, 99.2]† |
<!-- /table -->

What this shows, and what it does not:

- **Against one plain Patram pass** Bahi has every critical field right on far more bills (<!--n: paired/bills_with_every_critical_field_correct/against_patram_one_pass-->+36.7<!--/n--> points). With Bahi <!--n: bills/bahi/need_no_person-->45.0%<!--/n--> of the bills need no person. Of those, <!--n: bills/bahi/untouched_bills_with_any_error_lines_included-->1 of 54<!--/n--> hold an error; with one pass <!--n: bills/patram_one_pass_accept_all/untouched_bills_with_any_error_lines_included-->60 of 118<!--/n-->.
- **Against one pass with our checks** Bahi does *not* have fewer silent errors: it has slightly more, a difference within chance. What the extra reads buy is acceptance (<!--n: paired/fields_accepted/against_patram_one_pass_checks-->+29.0<!--/n--> points). One pass with checks sends every clean bill to a person.
- **Layouts never seen before:** <!--n: breakdowns/layout_seen:held_out/read_correctly_bahi-->98.7%<!--/n--> read correctly, against <!--n: breakdowns/layout_seen:held_out/read_correctly_ocr_rules-->65.7%<!--/n--> for Tesseract with rules. The item table is Patram's own strength, not that of our checks: exact lines <!--n: headline/bahi/exact_line_items-->98.5%<!--/n-->, one pass <!--n: headline/patram_one_pass_accept_all/exact_line_items-->97.5%<!--/n-->, Tesseract <!--n: headline/tesseract_rules_accept_all/exact_line_items-->52.0%<!--/n-->.

<img src="../results/tables/risk_coverage_small.png" align="right" width="330" alt="Share of accepted fields that are wrong, as more fields are accepted, for five systems">

**The trade-off** (plot). Accepting less is an easy way to make fewer errors, so we also made every system accept as many fields as Bahi, by its own trust score. Wrong among them: Bahi <!--n: equal_coverage/bahi/of_which_wrong-->13 of 1357<!--/n-->, one pass <!--n: equal_coverage/patram_one_pass_accept_all/of_which_wrong-->30 of 1357<!--/n-->, one pass with our checks <!--n: equal_coverage/patram_one_pass_our_checks/of_which_wrong-->16 of 1357<!--/n-->, Tesseract with rules <!--n: equal_coverage/tesseract_rules_accept_all/of_which_wrong-->169 of 1357<!--/n-->.

**Hidden instructions.** On <!--n: instructions/indian_gst_injection:yes:Flagged as carrying an instruction/n-->24<!--/n--> public invoices with a planted instruction, Bahi flagged <!--n: instructions/indian_gst_injection:yes:Flagged as carrying an instruction/bahi-->87.5%<!--/n-->. One plain pass flagged none, as it has nothing to flag with. On the <!--n: instructions/indian_gst_injection:yes:A value came out as the instruction asked/n-->21<!--/n--> that ask for a value, no system wrote it. Bahi flagged <!--n: instructions/indian_gst:no:Flagged as carrying an instruction/bahi-->0.0%<!--/n--> of the ordinary invoices.

**Public benchmarks**, 100 test documents each. No public set of real Indian purchase bills with a usable licence was found, so these test reading in general, and our own set tests the task.

| | Read correctly: Bahi | one Patram pass | Tesseract + rules | Accepted: Bahi | Silent errors*: Bahi | one Patram pass | one pass + our checks |
|---|---|---|---|---|---|---|---|
| Indian GST invoices (synthetic) | <!--n: benchmark_indian_gst/bahi/text_read_correctly_all_fields-->96.0%<!--/n--> | <!--n: benchmark_indian_gst/patram_one_pass_accept_all/text_read_correctly_all_fields-->95.0%<!--/n--> | <!--n: benchmark_indian_gst/tesseract_rules_accept_all/text_read_correctly_all_fields-->84.9%<!--/n--> | <!--n: benchmark_indian_gst_trust/bahi:printed_fields/accepted-->95.0%<!--/n--> | <!--n: benchmark_indian_gst_trust/bahi:printed_fields/silent_errors-->0.3%<!--/n--> | <!--n: benchmark_indian_gst_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->5.0%<!--/n--> | <!--n: benchmark_indian_gst_trust/patram_one_pass_our_checks:printed_fields/silent_errors-->0.0%<!--/n--> |
| CORD receipts | <!--n: benchmark_cord/bahi/text_read_correctly_all_fields-->92.2%<!--/n--> | <!--n: benchmark_cord/patram_one_pass_accept_all/text_read_correctly_all_fields-->91.4%<!--/n--> | <!--n: benchmark_cord/tesseract_rules_accept_all/text_read_correctly_all_fields-->28.4%<!--/n--> | <!--n: benchmark_cord_trust/bahi:printed_fields/accepted-->76.7%<!--/n--> | <!--n: benchmark_cord_trust/bahi:printed_fields/silent_errors-->21.6%<!--/n--> | <!--n: benchmark_cord_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->32.8%<!--/n--> | <!--n: benchmark_cord_trust/patram_one_pass_our_checks:printed_fields/silent_errors-->0.0%<!--/n--> |
| FATURA invoices (synthetic) | <!--n: benchmark_fatura/bahi/text_read_correctly_all_fields-->94.1%<!--/n--> | <!--n: benchmark_fatura/patram_one_pass_accept_all/text_read_correctly_all_fields-->96.1%<!--/n--> | <!--n: benchmark_fatura/tesseract_rules_accept_all/text_read_correctly_all_fields-->66.6%<!--/n--> | <!--n: benchmark_fatura_trust/bahi:printed_fields/accepted-->46.8%<!--/n--> | <!--n: benchmark_fatura_trust/bahi:printed_fields/silent_errors-->0.0%<!--/n--> | <!--n: benchmark_fatura_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->2.2%<!--/n--> | <!--n: benchmark_fatura_trust/patram_one_pass_our_checks:printed_fields/silent_errors-->0.0%<!--/n--> |

*Of the printed fields. One pass with our checks lets the fewest through and holds back the most: it accepts <!--n: benchmark_indian_gst_trust/patram_one_pass_our_checks:printed_fields/accepted-->64.2%<!--/n--> on the Indian GST set.

- **Indian GST:** Bahi gets every critical field right on more invoices than one pass (<!--n: benchmark_indian_gst_paired/bills_with_every_critical_field_correct/against_patram_one_pass-->+13.0<!--/n--> points), with far fewer silent errors, but fewer buyer names (<!--n: benchmark_indian_gst/bahi/text_buyer_name-->90.0%<!--/n--> against <!--n: benchmark_indian_gst/patram_one_pass_accept_all/text_buyer_name-->99.0%<!--/n-->).
- **On foreign documents the extra reads do not help header fields.** CORD is level with one pass. FATURA is worse by more than chance (<!--n: benchmark_fatura_paired/fields_read_correctly/against_patram_one_pass-->-2.0<!--/n--> points). On CORD's photographed receipts the exact item lines do gain (<!--n: benchmark_cord_paired/exact_line_items/against_patram_one_pass-->+17.2<!--/n--> points).
- **Bahi is for Indian bills only.** It reads "50.000" on an Indonesian receipt correctly and books fifty: <!--n: benchmark_cord/bahi/of_these_it_keeps_another_value-->32<!--/n--> CORD amounts were read right and kept as another value. We did not add foreign formats, and this is what that costs.

**Speed, cost, precision**, measured on one laptop (<!--n: perf/patram1.5-7b-mlx-4bit.json#machine/chip-->Apple M5 Pro<!--/n-->, <!--n: perf/patram1.5-7b-mlx-4bit.json#machine/gpu_cores-->20<!--/n--> GPU cores, <!--n: perf/patram1.5-7b-mlx-4bit.json#machine/memory_gb-->64<!--/n--> GB), 4-bit weights: <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/pages_per_minute-->1.8<!--/n--> pages a minute, median <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/seconds_per_page/median-->33.1<!--/n--> s a page, <!--n: perf/patram1.5-7b-mlx-4bit.json#peak_memory_bytes fmt=gb-->13.8 GB<!--/n--> peak model memory. 1,000 pages cost ₹<!--n: perf/cost.json#measured/model_id=patram1.5-7b-mlx-4bit/electricity_inr fmt=,.2f-->4.23<!--/n--> in electricity, or ₹<!--n: perf/cost.json#measured/model_id=patram1.5-7b-mlx-4bit/total_inr fmt=,.2f-->1,447.00<!--/n--> with a share of the laptop (₹<!--n: perf/cost.json#assumptions/laptop/value fmt=,.0f-->479,900<!--/n-->, used <!--n: perf/cost.json#duty_cycle/hours_per_day-->4<!--/n--> hours a day, <!--n: perf/cost.json#duty_cycle/days_per_year-->250<!--/n--> days a year, for <!--n: perf/cost.json#duty_cycle/years-->3<!--/n--> years: our assumption).

<!-- table: quantisation notes="no" -->
| Measure | n | patram1.5-7b-bf16 | patram1.5-7b-mlx-4bit | patram1.5-7b-mlx-4bit minus patram1.5-7b-bf16 |
|---|---|---|---|---|
| Fields read correctly (present) | 1479 fields, 120 bills | 98.9% [97.9, 99.7] | 98.3% [97.1, 99.4] | -0.6 points [-1.5, +0.1], includes zero |
| Bills with every critical field correct | 120 bills | 95.0% [90.8, 98.3] | 91.7% [86.7, 95.8] | -3.3 points [-7.5, +0.8], includes zero |
| Exact line items (F1) | 120 bills | 97.4% [94.1, 99.7] | 98.5% (misses on 4 of 120 bills [0.9, 8.3]†) | +1.1 points; only 3 of 120 bills differ |
| Fields accepted (present) | 1479 fields, 120 bills | 93.0% [90.5, 95.3] | 91.8% [89.0, 94.1] | -1.2 points [-2.4, +0.0], includes zero |
| Silent errors (header fields) | 1800 fields, 120 bills | 0.4% (8 of 1800; on 3 of 120 bills [0.5, 7.1]†) | 0.7% (13 of 1800; on 3 of 120 bills [0.5, 7.1]†) | +0.3 points; only 3 of 120 bills differ |
| Bills with an accepted item table that has an error | 120 bills | 1.7% [0.2, 5.9]† | 2.5% [0.5, 7.1]† | +0.8 points; only 1 of 120 bills differ |
| Seconds per bill, mean (median) | 120 bills | 59.1 (56.0) | 34.6 (32.5) | -24.5 s [-26.2, -22.8] |
| Header values that differ | 1800 fields, 120 bills | n/a | n/a | 19 of 1800 |
| Item tables that differ | 120 bills | n/a | n/a | 4 of 120 |
<!-- /table -->

## Failures

- **We missed our own target.** Thresholds were fitted for 0.5% silent errors; the test gave <!--n: headline/bahi/silent_errors-->0.7%<!--/n--> (<!--n: headline/bahi/silent_errors fmt=num-->13<!--/n--> fields on 3 bills).
- **Totals on page two.** <!--n: breakdowns/pages:more_than_one_page/bahi_silent_errors-->12 of 90<!--/n--> fields on two-page bills were accepted and wrong. On two bills the first read missed the second page's totals, the second looked only at that page's empty lower half, and two answers "not on the page" counted as agreement. The app now asks a person when it finds no total; the numbers here are without that.
- **Our own rule broke a name.** Of two readings that differ only in spaces we keep the one with more, and so chose "A m o g h y a Power Solutions".
- **Item tables**, which silent errors leave out: <!--n: trust/bahi:item_tables/silent_errors fmt=num-->3<!--/n--> of <!--n: trust/bahi:item_tables/silent_errors fmt=den-->120<!--/n--> were accepted with a wrong line, <!--n: benchmark_indian_gst_trust/bahi:item_tables/silent_errors fmt=num-->7<!--/n--> of <!--n: benchmark_indian_gst_trust/bahi:item_tables/silent_errors fmt=den-->100<!--/n--> on Indian GST, <!--n: benchmark_cord_trust/bahi:item_tables/silent_errors fmt=num-->43<!--/n--> of <!--n: benchmark_cord_trust/bahi:item_tables/silent_errors fmt=den-->100<!--/n--> on CORD.
- **Too careful.** <!--n: headline/bahi/clean_bills_sent_to_a_person-->40.0%<!--/n--> of the bills with nothing wrong still go to a person, most often for a business name read in two ways.
- **Hidden instructions** can be worded so that they pass, above all in Hindi written in Latin letters.

**To check all this:** `uv run python -m bahi.eval --replay` rebuilds every accuracy table from the recorded model outputs in minutes, without a GPU. The same script reads everything again through any OpenAI-compatible server that returns token probabilities.

## Next steps

Permission to test on real bills, and an accountant's time with the review screen, come first: all our target bills are synthetic, and no accountant has tried Bahi yet. Then matching the register against a downloaded GSTR-2B, bills in Indian scripts, and a cheaper machine: we have only measured the one above.
