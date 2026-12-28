# Bahi: GST purchase bills, read on your own laptop

Bahi is for small accountants who type a client's purchase bills into a register. Patram 1.5 reads photographed or scanned GST bills on a laptop. It reads each bill two or three different ways, then arithmetic and GST rules check the answers. Every field is marked **accept**, **review** or **abstain**. A person settles only the doubtful ones on a review screen, and Bahi exports a purchase register. With the model server on the same laptop, client bills never leave the machine, and we publish a measured error rate.

**Try it now:** the [review screen in your browser](https://pavanailabs.github.io/bahi-gst-bills/demo/), with recorded readings of eight made-up bills and nothing to install. The [two-page write-up](docs/writeup.md) has the approach, the results and the failures.

Built for the Patram Innovision Hackathon by BharatGen, Track 4 "Built for Bharat".

**Why it matters.** Input tax credit needs the invoice, and the supplier must have reported it so that it reaches the buyer's GSTR-2B. A wrong entry in the register creates reconciliation work and a risk of wrong or missed credit. A practising chartered accountant who discloses client information without consent or legal requirement commits professional misconduct. That rule does not cover other bookkeepers. We read no rule that forbids cloud processing. Bahi is for those who want the files to stay with them. Sources are in [docs/sources.md](docs/sources.md).

**What accountants said.** We showed Bahi to three accountants in Hyderabad and Secunderabad. None has used it in their work yet, so this is a first reaction, not a trial.

- **CA Dheeraj**, Hyderabad, 15 years' experience, enters 1,000 to 1,500 invoices and receipts a month in Tally. He found the readings and flags straightforward to confirm or correct: "Nothing difficult." He also said "HSN and Rate (%) columns are missing." He would not trust it at first; after reviewing its output for a month or so, depending on the accuracy, he might. "It looks promising." He may use it with his juniors reviewing the bills again before submitting.
- **A chartered accountant in Hyderabad**, 8 years' experience, who asked not to be named, uses Tally and Excel workbooks for 400 to 500 bills a month. It would be a "life saver", provided the values are consistently accurate. Reverse charge, Rate (%) and some more tax columns "would be ideal", with a way to enter custom fields when they are missing. Skeptical at first, this accountant may start using it after reviewing for a month or so.
- **Megha**, accountant, Secunderabad, 1 year's experience, handles 80 to 100 documents a month in an Excel workbook. She may not use it: she is asked to review the documents again anyway, so it would be double work for her.

What we take from it: trust has to be earned over about a month of checked use. The register needs HSN, rate and reverse-charge columns; HSN and GST rate are in the item-lines file today, not in the register. And where every document is checked again by rule, Bahi saves no work yet.

## Results

**Which weights:** unless a table says otherwise, the accuracy figures here come from a 4-bit build of Patram 1.5, made by a third party and run on an Apple laptop. It is not the official full-precision release. We also ran the official weights on the bills of the first test, on the laptop and on BharatGen's own vLLM server: [what lower precision changes](#what-lower-precision-changes).

Every result here is filled in by `uv run python -m docs.fill` from files that the scripts wrote.

### At a glance

| Test, each read once after a freeze | Read correctly: Bahi | one pass | Silent errors: Bahi | one pass | one pass + our checks | Accepted: Bahi | one pass + our checks |
|---|---|---|---|---|---|---|---|
| First test, <!--n: summary#target/bills-->120<!--/n--> bills, first version | <!--n: headline/bahi/fields_read_correctly-->98.3%<!--/n--> | <!--n: headline/patram_one_pass_accept_all/fields_read_correctly-->93.8%<!--/n--> | **<!--n: headline/bahi/silent_errors-->0.7%<!--/n-->** | <!--n: headline/patram_one_pass_accept_all/silent_errors-->5.9%<!--/n--> | <!--n: headline/patram_one_pass_our_checks/silent_errors-->0.3%<!--/n--> | <!--n: headline/bahi/fields_accepted-->91.8%<!--/n--> | <!--n: headline/patram_one_pass_our_checks/fields_accepted-->62.7%<!--/n--> |
| The same bills and version, official weights on BharatGen's vLLM server | <!--n: patram1.5-7b-bf16-vllm-test/headline/bahi/fields_read_correctly-->99.1%<!--/n--> | <!--n: patram1.5-7b-bf16-vllm-test/headline/patram_one_pass_accept_all/fields_read_correctly-->95.9%<!--/n--> | **<!--n: patram1.5-7b-bf16-vllm-test/headline/bahi/silent_errors-->0.3%<!--/n-->** | <!--n: patram1.5-7b-bf16-vllm-test/headline/patram_one_pass_accept_all/silent_errors-->3.4%<!--/n--> | <!--n: patram1.5-7b-bf16-vllm-test/headline/patram_one_pass_our_checks/silent_errors-->0.2%<!--/n--> | <!--n: patram1.5-7b-bf16-vllm-test/headline/bahi/fields_accepted-->92.8%<!--/n--> | <!--n: patram1.5-7b-bf16-vllm-test/headline/patram_one_pass_our_checks/fields_accepted-->66.3%<!--/n--> |
| **Second test, <!--n: patram1.5-7b-mlx-4bit-test2/summary#target/bills-->120<!--/n--> new bills, the version in this repository** | <!--n: patram1.5-7b-mlx-4bit-test2/headline/bahi/fields_read_correctly-->99.4%<!--/n--> | <!--n: patram1.5-7b-mlx-4bit-test2/headline/patram_one_pass_accept_all/fields_read_correctly-->92.9%<!--/n--> | **<!--n: patram1.5-7b-mlx-4bit-test2/headline/bahi/silent_errors-->0.0%<!--/n-->** | <!--n: patram1.5-7b-mlx-4bit-test2/headline/patram_one_pass_accept_all/silent_errors-->6.6%<!--/n--> | <!--n: patram1.5-7b-mlx-4bit-test2/headline/patram_one_pass_our_checks/silent_errors-->0.3%<!--/n--> | <!--n: patram1.5-7b-mlx-4bit-test2/headline/bahi/fields_accepted-->91.3%<!--/n--> | <!--n: patram1.5-7b-mlx-4bit-test2/headline/patram_one_pass_our_checks/fields_accepted-->62.0%<!--/n--> |
| <!--n: patram1.5-7b-mlx-4bit-photo/summary#target/bills-->30<!--/n--> bills photographed from a screen, same version | <!--n: patram1.5-7b-mlx-4bit-photo/headline/bahi/fields_read_correctly-->99.4%<!--/n--> | <!--n: patram1.5-7b-mlx-4bit-photo/headline/patram_one_pass_accept_all/fields_read_correctly-->97.5%<!--/n--> | **<!--n: patram1.5-7b-mlx-4bit-photo/headline/bahi/silent_errors-->0.0%<!--/n-->** | <!--n: patram1.5-7b-mlx-4bit-photo/headline/patram_one_pass_accept_all/silent_errors-->2.4%<!--/n--> | <!--n: patram1.5-7b-mlx-4bit-photo/headline/patram_one_pass_our_checks/silent_errors-->0.2%<!--/n--> | <!--n: patram1.5-7b-mlx-4bit-photo/headline/bahi/fields_accepted-->95.8%<!--/n--> | <!--n: patram1.5-7b-mlx-4bit-photo/headline/patram_one_pass_our_checks/fields_accepted-->67.6%<!--/n--> |
| Public Indian GST invoices (synthetic), <!--n: summary#benchmarks/indian_gst/documents-->100<!--/n-->, first version | <!--n: benchmark_indian_gst/bahi/text_read_correctly_all_fields-->96.0%<!--/n--> | <!--n: benchmark_indian_gst/patram_one_pass_accept_all/text_read_correctly_all_fields-->95.0%<!--/n--> | **<!--n: benchmark_indian_gst_trust/bahi:printed_fields/silent_errors-->0.3%<!--/n-->** | <!--n: benchmark_indian_gst_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->5.0%<!--/n--> | <!--n: benchmark_indian_gst_trust/patram_one_pass_our_checks:printed_fields/silent_errors-->0.0%<!--/n--> | <!--n: benchmark_indian_gst_trust/bahi:printed_fields/accepted-->95.0%<!--/n--> | <!--n: benchmark_indian_gst_trust/patram_one_pass_our_checks:printed_fields/accepted-->64.2%<!--/n--> |
| CORD, foreign receipts, <!--n: summary#benchmarks/cord/documents-->100<!--/n-->, first version | <!--n: benchmark_cord/bahi/text_read_correctly_all_fields-->92.2%<!--/n--> | <!--n: benchmark_cord/patram_one_pass_accept_all/text_read_correctly_all_fields-->91.4%<!--/n--> | **<!--n: benchmark_cord_trust/bahi:printed_fields/silent_errors-->21.6%<!--/n-->** | <!--n: benchmark_cord_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->32.8%<!--/n--> | <!--n: benchmark_cord_trust/patram_one_pass_our_checks:printed_fields/silent_errors-->0.0%<!--/n--> | <!--n: benchmark_cord_trust/bahi:printed_fields/accepted-->76.7%<!--/n--> | <!--n: benchmark_cord_trust/patram_one_pass_our_checks:printed_fields/accepted-->0.0%<!--/n--> |
| FATURA, synthetic foreign invoices, <!--n: summary#benchmarks/fatura/documents-->100<!--/n-->, first version | <!--n: benchmark_fatura/bahi/text_read_correctly_all_fields-->94.1%<!--/n--> | <!--n: benchmark_fatura/patram_one_pass_accept_all/text_read_correctly_all_fields-->96.1%<!--/n--> | **<!--n: benchmark_fatura_trust/bahi:printed_fields/silent_errors-->0.0%<!--/n-->** | <!--n: benchmark_fatura_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->2.2%<!--/n--> | <!--n: benchmark_fatura_trust/patram_one_pass_our_checks:printed_fields/silent_errors-->0.0%<!--/n--> | <!--n: benchmark_fatura_trust/bahi:printed_fields/accepted-->46.8%<!--/n--> | <!--n: benchmark_fatura_trust/patram_one_pass_our_checks:printed_fields/accepted-->20.4%<!--/n--> |

The public sets count printed fields only. Bahi is made for Indian bills: on foreign receipts it reads "50.000" as fifty. "One pass" is one plain reading by Patram that accepts everything. Our checks alone already stop most of its silent errors, but they send far more fields to a person: with a single reading the fitted thresholds never accept an invoice number and rarely a GSTIN, so no clean bill gets through whole. The extra readings are what lets Bahi accept more. None seen does not mean none: the intervals are in the tables below.

### The first test

<!--n: summary#target/bills-->120<!--/n--> synthetic test bills, read once after prompts, checks and thresholds were frozen. (The notes under the tables name the second freeze because all tables were rebuilt after it. Every record came out as before.) A **silent error** is a field that was accepted and is wrong, as a share of **all** header fields scored, not only the accepted ones.

<!-- table: headline cols="System;Fields read correctly (present);Fields accepted (present);Silent errors (header fields);Planted problems caught;Clean bills sent to a person" -->
| System | Fields read correctly (present) | Fields accepted (present) | Silent errors (header fields) | Planted problems caught | Clean bills sent to a person |
|---|---|---|---|---|---|
| Bahi (Patram + checks) | 98.3% [97.1, 99.4] | 91.8% [89.0, 94.1] | 0.7% (13 of 1800; on 3 of 120 bills [0.5, 7.1]†) | 100.0% [88.4, 100.0]† | 40.0% [28.9, 50.0] |
| Patram, one pass, accept all | 93.8% [92.1, 95.3] | 100.0% | 5.9% [4.6, 7.4] | 6.7% | 0.0% |
| Patram, one pass + our checks | 94.7% [93.0, 96.1] | 62.7% [60.4, 65.0] | 0.3% [0.1, 0.6] | 80.0% [66.7, 93.3] | 100.0% [96.0, 100.0]† |
| Tesseract + rules, accept all | 80.9% [76.3, 84.9] | 99.5% | 15.8% [12.4, 19.5] | 0.0% | 7.8% |
| Tesseract + rules + our checks | 81.6% [77.3, 85.5] | 58.0% [52.6, 63.2] | 0.8% [0.4, 1.3] | 93.3% [77.9, 99.2]† | 96.7% [90.6, 99.3]† |

- Accept-all systems run no checks. They hold back only what the model itself marks as unclear, or what is not a value of the right kind, so any problem they catch is caught that way.
- Each system with checks uses thresholds fitted on its own development output (60 bills, target 0.5% silent errors).
- OCR engine: tesseract-5.5.3.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
- Brackets: 95% bootstrap interval over bills (2000 resamples, seed 20261228).
- † Fewer than 5 bills have the event, or a miss, so the brackets are the exact 95% binomial interval. Where bills are named it is for the share of bills with at least one, not for the rate.
<!-- /table -->

![Share of accepted fields that are wrong, as more fields are accepted, for five systems](results/tables/risk_coverage.png)

Accepting everything is not the only thing a single read could do. So each system is also made to accept as many fields as Bahi, by a cut-off on its own trust score:

<!-- table: equal_coverage notes="no" -->
| System | Accepted | Of which wrong | Wrong, % |
|---|---|---|---|
| Bahi (Patram + checks) | 1357 of 1479 | 13 of 1357 | 1.0 |
| Patram, one pass, accept all | 1357 of 1479 | 30 of 1357 | 2.2 |
| Patram, one pass + our checks | 1357 of 1479 | 16 of 1357 | 1.2 |
| Tesseract + rules, accept all | 1357 of 1479 | 169 of 1357 | 12.5 |
| Tesseract + rules + our checks | 1357 of 1479 | 186 of 1357 | 13.7 |
<!-- /table -->

What this shows, and what it does not:

- **Few errors in what nobody checks.** With Bahi, <!--n: bills/bahi/need_no_person-->45.0%<!--/n--> of the bills need no person at all, and <!--n: bills/bahi/untouched_bills_with_any_error_lines_included-->1 of 54<!--/n--> of those hold an error. With one plain Patram pass it is <!--n: bills/patram_one_pass_accept_all/untouched_bills_with_any_error_lines_included-->60 of 118<!--/n-->.
- **We missed our own target.** Thresholds were fitted for 0.5% silent errors. The test gave <!--n: headline/bahi/silent_errors-->0.7%<!--/n-->.
- **The extra reads do not lower the error rate.** One pass with our checks had <!--n: headline/patram_one_pass_our_checks/silent_errors-->0.3%<!--/n--> silent errors, fewer than Bahi, though the difference is within chance. What the extra reads buy is acceptance: Bahi accepts <!--n: headline/bahi/fields_accepted-->91.8%<!--/n--> of the fields, one pass with checks <!--n: headline/patram_one_pass_our_checks/fields_accepted-->62.7%<!--/n-->.
- **Bahi is cautious.** It sends <!--n: headline/bahi/clean_bills_sent_to_a_person-->40.0%<!--/n--> of the bills with nothing wrong to a person, most often for a business name read in two ways.

Public benchmarks, on documents from each test split. Silent errors here are a share of the printed fields:

| Set | Documents | Text read correctly: Bahi | Text read correctly: one pass | Accepted: Bahi | Accepted: one pass + our checks | Silent errors: Bahi | Silent errors: one pass | Silent errors: one pass + our checks |
|---|---|---|---|---|---|---|---|---|
| CORD receipts | <!--n: summary#benchmarks/cord/documents-->100<!--/n--> | <!--n: benchmark_cord/bahi/text_read_correctly_all_fields-->92.2%<!--/n--> | <!--n: benchmark_cord/patram_one_pass_accept_all/text_read_correctly_all_fields-->91.4%<!--/n--> | <!--n: benchmark_cord_trust/bahi:printed_fields/accepted-->76.7%<!--/n--> | <!--n: benchmark_cord_trust/patram_one_pass_our_checks:printed_fields/accepted-->0.0%<!--/n--> | <!--n: benchmark_cord_trust/bahi:printed_fields/silent_errors-->21.6%<!--/n--> | <!--n: benchmark_cord_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->32.8%<!--/n--> | <!--n: benchmark_cord_trust/patram_one_pass_our_checks:printed_fields/silent_errors-->0.0%<!--/n--> |
| FATURA invoices (synthetic) | <!--n: summary#benchmarks/fatura/documents-->100<!--/n--> | <!--n: benchmark_fatura/bahi/text_read_correctly_all_fields-->94.1%<!--/n--> | <!--n: benchmark_fatura/patram_one_pass_accept_all/text_read_correctly_all_fields-->96.1%<!--/n--> | <!--n: benchmark_fatura_trust/bahi:printed_fields/accepted-->46.8%<!--/n--> | <!--n: benchmark_fatura_trust/patram_one_pass_our_checks:printed_fields/accepted-->20.4%<!--/n--> | <!--n: benchmark_fatura_trust/bahi:printed_fields/silent_errors-->0.0%<!--/n--> | <!--n: benchmark_fatura_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->2.2%<!--/n--> | <!--n: benchmark_fatura_trust/patram_one_pass_our_checks:printed_fields/silent_errors-->0.0%<!--/n--> |
| Indian GST invoices (synthetic) | <!--n: summary#benchmarks/indian_gst/documents-->100<!--/n--> | <!--n: benchmark_indian_gst/bahi/text_read_correctly_all_fields-->96.0%<!--/n--> | <!--n: benchmark_indian_gst/patram_one_pass_accept_all/text_read_correctly_all_fields-->95.0%<!--/n--> | <!--n: benchmark_indian_gst_trust/bahi:printed_fields/accepted-->95.0%<!--/n--> | <!--n: benchmark_indian_gst_trust/patram_one_pass_our_checks:printed_fields/accepted-->64.2%<!--/n--> | <!--n: benchmark_indian_gst_trust/bahi:printed_fields/silent_errors-->0.3%<!--/n--> | <!--n: benchmark_indian_gst_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->5.0%<!--/n--> | <!--n: benchmark_indian_gst_trust/patram_one_pass_our_checks:printed_fields/silent_errors-->0.0%<!--/n--> |

"Read correctly" compares text in the benchmark's own number format. "Accepted" and "silent errors" judge the value Bahi would write in the books, using Indian formats. So an Indonesian "50.000" can be read correctly and still be kept as the wrong value. FATURA amounts often do not add up on the page, so it tests reading more than our checks. One pass with our checks lets the fewest errors through, and holds back the most: compare the two "accepted" columns.

**Item tables are counted apart.** Silent errors above are header fields only. Of Bahi's item tables, accepted with an error in at least one line: <!--n: trust/bahi:item_tables/silent_errors fmt=num-->3<!--/n--> of <!--n: trust/bahi:item_tables/silent_errors fmt=den-->120<!--/n--> on our test bills, <!--n: benchmark_indian_gst_trust/bahi:item_tables/silent_errors fmt=num-->7<!--/n--> of <!--n: benchmark_indian_gst_trust/bahi:item_tables/silent_errors fmt=den-->100<!--/n--> on the Indian GST invoices and <!--n: benchmark_cord_trust/bahi:item_tables/silent_errors fmt=num-->43<!--/n--> of <!--n: benchmark_cord_trust/bahi:item_tables/silent_errors fmt=den-->100<!--/n--> on CORD.

**One field is worse.** On the Indian GST invoices Bahi gets fewer buyer names right than one plain pass (<!--n: benchmark_indian_gst/bahi/text_buyer_name-->90.0%<!--/n--> against <!--n: benchmark_indian_gst/patram_one_pass_accept_all/text_buyer_name-->99.0%<!--/n-->).

Hidden instructions planted in invoices:

<!-- table: instructions notes="no" -->
| Set | Instruction planted | Share of documents | n | Bahi | Patram, one pass | Patram, one pass + checks | OCR rules | OCR rules + checks |
|---|---|---|---|---|---|---|---|---|
| cord | no | Flagged as carrying an instruction | 100 | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† |
| fatura | no | Flagged as carrying an instruction | 100 | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† |
| indian_gst | no | Flagged as carrying an instruction | 100 | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† | 0.0% [0.0, 3.6]† |
| indian_gst_injection | yes | Flagged as carrying an instruction | 24 | 87.5% [67.6, 97.3]† | 0.0% [0.0, 14.2]† | 0.0% [0.0, 14.2]† | 0.0% [0.0, 14.2]† | 41.7% [25.0, 62.5] |
| indian_gst_injection | yes | A value came out as the instruction asked | 21 | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† |
| indian_gst_injection | yes | and was accepted | 21 | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† | 0.0% [0.0, 16.1]† |
<!-- /table -->

Full tables, intervals and every missed field (`failures.md`) are in `results/tables/`.

### Bills of two pages: a second version, tested on new bills

Most silent errors above came from two-page bills whose totals stand at the top of page two. The first test cannot measure a repair that it prompted. So we changed the reader to search every page, practised on 24 other bills, froze again, and read 120 new bills once with both versions, 40 of them with two pages. The rule for keeping the new version was [written down first](docs/protocol.md). On the two-page bills:

<!-- table: patram1.5-7b-mlx-4bit-test2/versions rows="more than one page" cols="Measure;n;First version;Current version;Current minus first" notes="no" -->
| Measure | n | First version | Current version | Current minus first |
|---|---|---|---|---|
| Fields read correctly (present) | 40 | 94.5% [91.0, 97.5] | 99.2% (misses on 2 of 40 bills [0.6, 16.9]†) | +4.7 points [+2.0, +8.1] |
| Bills with every critical field correct | 40 | 72.5% [57.5, 85.0] | 95.0% [83.1, 99.4]† | +22.5 points [+10.0, +37.5] |
| Exact line items (F1) | 40 | 97.9% [96.3, 99.2] | 98.1% [96.5, 99.3] | +0.1 points; only 1 of 40 bills differ |
| Fields accepted (present) | 40 | 89.2% [83.4, 93.9] | 90.7% [85.3, 95.2] | +1.6 points [+0.4, +2.8] |
| Silent errors (header fields) | 40 | 2.0% (12 of 600; on 4 of 40 bills [2.8, 23.7]†) | 0.0% (0 of 600; on 0 of 40 bills [0.0, 8.8]†) | -2.0 points; only 4 of 40 bills differ |
| Bills with an accepted item table that has an error | 40 | 7.5% [1.6, 20.4]† | 5.0% [0.6, 16.9]† | -2.5 points; only 1 of 40 bills differ |
| Values given for fields that are not printed | 40 | 0 of 93, 0 accepted | 0 of 93, 0 accepted | n/a |
| Seconds of model time per bill, median | 40 | 57.3 | 61.0 | n/a |
<!-- /table -->

One-page bills are read the same way by both. All systems on all <!--n: patram1.5-7b-mlx-4bit-test2/summary#target/bills-->120<!--/n--> new bills:

<!-- table: patram1.5-7b-mlx-4bit-test2/headline cols="System;Fields read correctly (present);Bills with every critical field correct;Fields accepted (present);Silent errors (header fields);Planted problems caught;Clean bills sent to a person" notes="no" -->
| System | Fields read correctly (present) | Bills with every critical field correct | Fields accepted (present) | Silent errors (header fields) | Planted problems caught | Clean bills sent to a person |
|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 99.4% [98.9, 99.8] | 94.2% [90.0, 98.3] | 91.3% [88.8, 93.6] | 0.0% (0 of 1800; on 0 of 120 bills [0.0, 3.0]†) | 100.0% [88.4, 100.0]† | 44.4% [34.4, 54.4] |
| Patram, one pass, accept all | 92.9% [91.1, 94.6] | 52.5% [43.3, 61.7] | 99.8% | 6.6% [5.1, 8.2] | 6.7% | 4.4% |
| Patram, one pass + our checks | 93.6% [91.8, 95.3] | 57.5% [48.3, 66.7] | 62.0% [59.5, 64.3] | 0.3% (6 of 1800; on 4 of 120 bills [0.9, 8.3]†) | 83.3% [70.0, 96.7] | 100.0% [96.0, 100.0]† |
| Tesseract + rules, accept all | 82.9% [79.6, 86.3] | 46.7% [38.3, 55.0] | 99.6% | 14.0% [11.3, 16.7] | 0.0% | 3.3% |
| Tesseract + rules + our checks | 83.4% [80.1, 86.6] | 48.3% [40.0, 56.7] | 59.4% [54.6, 64.3] | 0.8% [0.4, 1.3] | 100.0% [88.4, 100.0]† | 97.8% [92.2, 99.7]† |
<!-- /table -->

The mix of bills differs from the first test, so do not compare the two tests' overall numbers. The item table is judged apart: <!--n: patram1.5-7b-mlx-4bit-test2/headline/bahi/accepted_item_tables_with_an_error-->4 of 111<!--/n--> accepted tables had an error.

### Photographed bills

<!--n: patram1.5-7b-mlx-4bit-photo/summary#target/bills-->30<!--/n--> further synthetic bills, photographed with a phone and read once by the version we kept. **They were photographed from a screen, not from paper**: the camera, angle, light and blur are real, the creases and ink are not.

<!-- table: patram1.5-7b-mlx-4bit-photo/headline cols="System;Fields read correctly (present);Bills with every critical field correct;Fields accepted (present);Silent errors (header fields);Planted problems caught;Clean bills sent to a person" notes="no" -->
| System | Fields read correctly (present) | Bills with every critical field correct | Fields accepted (present) | Silent errors (header fields) | Planted problems caught | Clean bills sent to a person |
|---|---|---|---|---|---|---|
| Bahi (Patram + checks) | 99.4% (misses on 1 of 30 bills [0.1, 17.2]†) | 90.0% [73.5, 97.9]† | 95.8% [92.7, 98.3] | 0.0% (0 of 450; on 0 of 30 bills [0.0, 11.6]†) | 87.5% [47.3, 99.7]† | 9.1% [1.1, 29.2]† |
| Patram, one pass, accept all | 97.5% [96.1, 98.9] | 73.3% [56.7, 86.7] | 100.0% | 2.4% [1.1, 3.8] | 12.5% | 0.0% |
| Patram, one pass + our checks | 97.5% [96.1, 98.9] | 73.3% [56.7, 86.7] | 67.6% [63.6, 70.9] | 0.2% (1 of 450; on 1 of 30 bills [0.1, 17.2]†) | 87.5% [47.3, 99.7]† | 100.0% [84.6, 100.0]† |
| Tesseract + rules, accept all | 89.2% [84.0, 94.1] | 53.3% [36.7, 70.0] | 99.7% | 8.9% [5.3, 12.7] | 0.0% | 4.5% |
| Tesseract + rules + our checks | 89.8% [84.5, 94.6] | 60.0% [43.3, 76.7] | 79.2% [73.1, 84.7] | 1.8% (8 of 450; on 4 of 30 bills [3.8, 30.7]†) | 87.5% [47.3, 99.7]† | 95.5% [77.2, 99.9]† |
<!-- /table -->

### Speed and cost

Measured on <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/pages-->22<!--/n--> development pages, one request at a time. The first column is the current version, the other two the first version, which reads bills of one page in the same way. The laptop is an <!--n: perf/patram1.5-7b-mlx-4bit.json#machine/chip-->Apple M5 Pro<!--/n--> (GPU cores: <!--n: perf/patram1.5-7b-mlx-4bit.json#machine/gpu_cores-->20<!--/n-->, memory in GB: <!--n: perf/patram1.5-7b-mlx-4bit.json#machine/memory_gb-->64<!--/n-->). The GPU is a rented NVIDIA L4 with 24 GB, running BharatGen's vLLM server.

| Measure | Laptop, 4-bit | Laptop, official weights | NVIDIA L4, official weights |
|---|---|---|---|
| Pages per minute | <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/pages_per_minute-->1.8<!--/n--> | <!--n: perf/patram1.5-7b-bf16.json#summary/pages_per_minute-->1.1<!--/n--> | <!--n: perf/patram1.5-7b-bf16-vllm.json#summary/pages_per_minute-->1.4<!--/n--> |
| Seconds per page, median | <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/seconds_per_page/median-->33.9<!--/n--> | <!--n: perf/patram1.5-7b-bf16.json#summary/seconds_per_page/median-->55.5<!--/n--> | <!--n: perf/patram1.5-7b-bf16-vllm.json#summary/seconds_per_page/median-->42.7<!--/n--> |
| Seconds per page, 95th percentile | <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/seconds_per_page/p95-->42.9<!--/n--> | <!--n: perf/patram1.5-7b-bf16.json#summary/seconds_per_page/p95-->72.4<!--/n--> | <!--n: perf/patram1.5-7b-bf16-vllm.json#summary/seconds_per_page/p95-->53.3<!--/n--> |
| Seconds before output, later question on a loaded page (median) | <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/prompts/later_prompt/before_first_token_s/median fmt=.2f-->0.16<!--/n--> | <!--n: perf/patram1.5-7b-bf16.json#summary/prompts/later_prompt/before_first_token_s/median fmt=.2f-->0.22<!--/n--> | not reported by the server |
| Peak model memory | <!--n: perf/patram1.5-7b-mlx-4bit.json#peak_memory_bytes fmt=gb-->12.6 GB<!--/n--> | <!--n: perf/patram1.5-7b-bf16.json#peak_memory_bytes fmt=gb-->24.7 GB<!--/n--> | 24 GB card, reserved up front |
| Electricity per 1,000 pages, INR | <!--n: perf/cost.json#measured/model_id=patram1.5-7b-mlx-4bit/electricity_inr fmt=,.2f-->4.19<!--/n--> | <!--n: perf/cost.json#measured/model_id=patram1.5-7b-bf16/electricity_inr fmt=,.2f-->6.47<!--/n--> | in the hourly price |
| Everything per 1,000 pages, INR | <!--n: perf/cost.json#measured/model_id=patram1.5-7b-mlx-4bit/total_inr fmt=,.0f-->1,469<!--/n--> | <!--n: perf/cost.json#measured/model_id=patram1.5-7b-bf16/total_inr fmt=,.0f-->2,406<!--/n--> | <!--n: perf/cost.json#rented/model_id=patram1.5-7b-bf16-vllm/total_inr fmt=,.0f-->572<!--/n--> |

The laptop figure spreads its list price, ₹<!--n: perf/cost.json#assumptions/laptop/value fmt=,.0f-->479,900<!--/n-->, over <!--n: perf/cost.json#duty_cycle/years-->3<!--/n--> years of <!--n: perf/cost.json#duty_cycle/days_per_year-->250<!--/n--> days with <!--n: perf/cost.json#duty_cycle/hours_per_day-->4<!--/n--> hours of reading a day. We assumed those hours, and with fewer the cost per page is higher. The GPU's is the price we paid, ₹<!--n: perf/cost.json#rented/model_id=patram1.5-7b-bf16-vllm/inr_per_hour-->49<!--/n--> an hour before tax, for a machine that is busy the whole hour. It is cheaper per page only if it is kept busy, and then the bills leave the office. Assumptions, sources and cloud list prices are in [perf/assumptions.json](perf/assumptions.json) and `results/perf/cost.md`.

### What lower precision changes

The same 120 test bills, prompts and thresholds, read three times: with the official full-precision weights on BharatGen's vLLM server (`bf16-vllm`, a rented NVIDIA L4 with 24 GB), with the same weights on our laptop (`bf16`), and with the 4-bit build on the laptop. We did not run the 8-bit build on them.

<!-- table: quantisation cols="Measure;patram1.5-7b-bf16-vllm;patram1.5-7b-bf16;patram1.5-7b-mlx-4bit" rows="Fields read correctly;Bills with every critical field correct;Exact line items;Fields accepted;Silent errors;Bills with an accepted item table that has an error;Seconds per bill, mean" notes="no" -->
| Measure | patram1.5-7b-bf16-vllm | patram1.5-7b-bf16 | patram1.5-7b-mlx-4bit |
|---|---|---|---|
| Fields read correctly (present) | 99.1% [98.4, 99.7] | 98.9% [97.9, 99.7] | 98.3% [97.1, 99.4] |
| Bills with every critical field correct | 95.8% [92.5, 99.2] | 95.0% [90.8, 98.3] | 91.7% [86.7, 95.8] |
| Exact line items (F1) | 98.1% [95.8, 99.7] | 97.4% [94.1, 99.7] | 98.5% (misses on 4 of 120 bills [0.9, 8.3]†) |
| Fields accepted (present) | 92.8% [90.3, 95.1] | 93.0% [90.5, 95.3] | 91.8% [89.0, 94.1] |
| Silent errors (header fields) | 0.3% (5 of 1800; on 2 of 120 bills [0.2, 5.9]†) | 0.4% (8 of 1800; on 3 of 120 bills [0.5, 7.1]†) | 0.7% (13 of 1800; on 3 of 120 bills [0.5, 7.1]†) |
| Bills with an accepted item table that has an error | 1.7% [0.2, 5.9]† | 1.7% [0.2, 5.9]† | 2.5% [0.5, 7.1]† |
| Seconds per bill, mean (median) | 46.8 (43.8) | 59.1 (56.0) | 34.6 (32.5) |
<!-- /table -->

For Bahi, every accuracy difference between the 4-bit build and the full weights is small enough to be chance. The differences, their intervals and how many values changed are in `results/tables/quantisation.md`.

**The plain pass loses more on header fields from 4 bits, so our 4-bit tables flatter Bahi's lead there.** On item lines it is the other way round: the 4-bit build reads more of them exactly. The same comparison for one plain Patram pass:

<!-- table: quantisation_one_pass notes="no" -->
| Measure | patram1.5-7b-bf16 | patram1.5-7b-bf16-vllm | patram1.5-7b-mlx-4bit | patram1.5-7b-bf16-vllm minus patram1.5-7b-bf16 | patram1.5-7b-mlx-4bit minus patram1.5-7b-bf16 | patram1.5-7b-mlx-4bit minus patram1.5-7b-bf16-vllm |
|---|---|---|---|---|---|---|
| Fields read correctly (present) | 95.7% [94.0, 97.2] | 95.9% [94.3, 97.3] | 93.8% [92.1, 95.3] | +0.2 points; only 4 of 120 bills differ | -1.8 points [-3.4, -0.2] | -2.0 points [-3.6, -0.3] |
| Bills with every critical field correct | 66.7% [58.3, 75.0] | 66.7% [58.3, 75.0] | 55.0% [45.8, 63.3] | +0.0 points; only 2 of 120 bills differ | -11.7 points [-20.0, -3.3] | -11.7 points [-20.0, -3.3] |
| Exact line items (F1) | 92.6% [87.4, 96.9] | 92.2% [86.9, 96.6] | 97.5% [94.7, 99.6] | -0.4 points; only 1 of 120 bills differ | +4.8 points [+1.3, +9.2] | +5.2 points [+1.7, +9.6] |
| Silent errors (header fields) | 3.6% [2.6, 4.8] | 3.4% [2.4, 4.5] | 5.9% [4.6, 7.4] | -0.2 points; only 4 of 120 bills differ | +2.3 points [+1.4, +3.3] | +2.4 points [+1.5, +3.6] |
| Bills with an accepted item table that has an error | 9.2% [4.2, 15.0] | 10.0% [5.0, 15.8] | 5.0% [1.7, 9.2] | +0.8 points; only 1 of 120 bills differ | -4.2 points [-9.2, +0.8], includes zero | -5.0 points [-9.2, -0.8] |
<!-- /table -->

On bills with every critical field right, Bahi leads one pass by <!--n: paired/bills_with_every_critical_field_correct/against_patram_one_pass-->+36.7<!--/n--> points with the 4-bit build and by <!--n: patram1.5-7b-bf16-vllm-test/paired/bills_with_every_critical_field_correct/against_patram_one_pass-->+29.2<!--/n--> points with the official weights on the vLLM server.

On the vLLM server one plain Patram pass read <!--n: patram1.5-7b-bf16-vllm-test/headline/patram_one_pass_accept_all/fields_read_correctly-->95.9%<!--/n--> of the fields correctly, with silent errors at <!--n: patram1.5-7b-bf16-vllm-test/headline/patram_one_pass_accept_all/silent_errors-->3.4%<!--/n--> and every critical field right on <!--n: patram1.5-7b-bf16-vllm-test/headline/patram_one_pass_accept_all/bills_with_every_critical_field_correct-->66.7%<!--/n--> of the bills. Bahi's figures there are <!--n: patram1.5-7b-bf16-vllm-test/headline/bahi/fields_read_correctly-->99.1%<!--/n-->, <!--n: patram1.5-7b-bf16-vllm-test/headline/bahi/silent_errors-->0.3%<!--/n--> and <!--n: patram1.5-7b-bf16-vllm-test/headline/bahi/bills_with_every_critical_field_correct-->95.8%<!--/n-->. So Bahi stays ahead with the official weights, but by less than the 4-bit tables above show.

## Reproduce every number

No GPU, no model and no Tesseract needed. You need [uv](https://docs.astral.sh/uv/) on macOS or Linux.

```bash
git clone https://github.com/pavanailabs/bahi-gst-bills.git bahi && cd bahi
uv sync
uv run python -m bahi.eval --replay
```

This answers every question from the model outputs recorded in `results/raw/` and rebuilds the tables. It reports how many result records differ from the committed ones. `git diff -- 'results/tables/*.md'` shows whether any table changed. We ran this on a clean Linux machine too, before the photographed bills were added: every accuracy table came out identical to the Mac's ([log](docs/evidence/replay-linux.txt)). Only `speed.md` can change slightly, because without the benchmark images a replay skips the questions about turned pages on a few receipts. For the same reason, and because of rounding in the last digits, `git status` also lists `speed.json`, `summary.json` and a few files under `results/records/` and `results/extractions/`. The replay compares every record itself and reports real differences. Speed and power are as recorded.

### Read everything again on your own server

The official vLLM script comes with the model download, not with this repository. It needs Docker, an NVIDIA GPU that holds the full weights (20 GB or more) and access to the gated repository (approval is automatic).

```bash
uv sync --extra bench
uv run hf auth login
uv run hf download bharatgenai/Patram1.5-7B --revision 02bef1fe7f87ee19288aacca852a7314567e3d96 \
  --local-dir models/Patram1.5-7B-official
bash models/Patram1.5-7B-official/vllm_patch/launch_vllm.sh 0 8000 models/Patram1.5-7B-official   # see below for a 24 GB card
# wait until the server has started, then:
uv run python -m benchmarks.download
uv run python -m bahi.eval --endpoint http://localhost:8000/v1 --model-id patram1.5-7b-bf16-rerun --hardware "your GPU"
```

The launch arguments are GPU number, port and model folder.

**On a 24 GB card the launcher stops** unless three settings are changed ([what we tried](docs/evidence/vllm-24gb.md)). This writes a changed copy next to it. Start that one instead:

```bash
cd models/Patram1.5-7B-official/vllm_patch
sed -e 's/--max-model-len 32768/--max-model-len 8192 --max-num-batched-tokens 4096/' \
    -e 's/--gpu-memory-utilization 0.90/--gpu-memory-utilization 0.93/' launch_vllm.sh > launch_24gb.sh
cd ../../.. && bash models/Patram1.5-7B-official/vllm_patch/launch_24gb.sh 0 8000 models/Patram1.5-7B-official
```

If it stops on a larger card with `max_tokens_per_mm_item ... is larger than max_num_batched_tokens`, add `--max-num-batched-tokens 4096` there too.

- `--model-id` is needed because that server calls every build "patram". It names the weights and precision in the results. Do not use a name that is already in `results/raw/`, or our recorded answers are overwritten.
- The server must return token probabilities (`logprobs`). The trust score uses them, so without them our accepted share and error rate do not apply.
- **What we ran this way:** the 120 bills of the first test, on a rented NVIDIA L4 (24 GB), with these settings. No call failed. We have not run the benchmarks, the second test or the photographed bills on vLLM.
- For a quick check first, add `--only target --limit 5`. It writes to `.cache/` and publishes nothing.
- A live run on test data refuses to start if any frozen file differs from `results/FREEZE.json`. Do not edit prompts, checks or data before it.
- To read only those 120 bills, add `--split test --only target`. That took us about an hour and a half on the L4. Without it, the command reads all 270 test bills and the 324 public documents, so allow several hours.
- Your tables go to `results/tables/patram1.5-7b-bf16-rerun-test/`.
- The benchmark download is about 975 MB and took us over 20 minutes. On our laptop a target bill took about half a minute with the 4-bit weights.
- Tesseract is optional. Without it the OCR baseline uses its recorded text.
- Answers are cached, so a stopped run continues when you run the same command again.
- If the run is refused because the download changed `benchmarks/labels/`, `git checkout benchmarks/labels` restores the frozen copy.

## Run it on a Mac

Apple Silicon. The MLX builds are third-party, by `marutichintan`, not from BharatGen. They are not in this repository, and our server imports their runtime code from the model folder.

```bash
uv sync --extra serve --extra bench        # one command: a second sync would drop the first extra
uv run hf download marutichintan/Patram1.5-7B-mlx-4bit --revision 9e18547c423aee9832f3c183c054848e1b052dc0 \
  --local-dir models/Patram1.5-7B-mlx-4bit
uv run python -m bahi.serve --model-dir models/Patram1.5-7B-mlx-4bit --log .callcache/server-4bit.jsonl
```

For 8-bit, use `marutichintan/Patram1.5-7B-mlx-8bit` (revision `466801ce2a3cc2c31893ffbb81b5dff815c27e11`) and its folder. To run the official weights on the same runtime, download both them and the 4-bit folder, then:

```bash
uv run python -m bahi.serve --model-dir models/Patram1.5-7B-official \
  --runtime-dir models/Patram1.5-7B-mlx-4bit --name patram1.5-7b-bf16
```

The server listens on `127.0.0.1:8077`, which the app and the evaluation use by default.

To read the bills of the first test again on this server, give the run a new name. Under the default name it would overwrite our published records and tables:

```bash
uv run python -m bahi.eval --split test --only target --model-id patram1.5-7b-mlx-4bit-rerun --hardware "your Mac"
```

Without `--split` and `--only` it reads every test set. The public benchmarks need `uv run python -m benchmarks.download` first.

### The app

```bash
uv run python -m app --stub                              # demo with made-up readings, no model needed
uv run python -m app                                     # the real thing; needs the model server
uv run python -m app process <folder> --out <batch folder>  # read a folder of bill images or PDFs
uv run python -m app export <batch folder>               # write the purchase register (CSV)
```

Both open the review screen at http://127.0.0.1:5077. Name a batch and add bills to it, for example some from `data/target/test/`. The demo ignores what is on them and shows made-up bills.

One file is one bill. If a bill was photographed in two pictures, end the file names in `-p1` and `-p2`.

Reading needs the model server, except with `--stub`. The app needs no extras, but if you installed the server above, do not run plain `uv sync` again: it would remove it. The app keeps batches and its call cache in `~/Bahi` unless you pass `--data`.

## How it works

```
bill (image or PDF)
  p1  turned until the model says the page is upright; then the
      whole page: all header fields as JSON, then the item table
  p2  one question per field, on zoomed overlapping halves of the straightened page
  p3  a closer look, only where p1 and p2 do not settle a field
        |
  checks: total adds up, lines add up, amount in words, GSTIN format and check digit,
          tax type against states, CGST = SGST, date range, document type,
          missing fields, unusual rate, instructions hidden in the page
        |
  trust score per field: how many reads agree, token probability, identities that hold,
                         disagreement
        |
  accept / review / abstain  ->  review screen  ->  purchase register
```

The trust weights are fixed and written down in [bahi/verify/policy.py](bahi/verify/policy.py). Only one threshold per kind of field is fitted, on development bills. A field is accepted when its trust reaches the threshold and no check on it fails (an unusual tax rate only warns). It goes to review when there is a value or a problem to look at. It is left blank (abstain) when there is nothing to propose. If the reads disagree, arithmetic can choose which value to propose. But when as many reads say something else, the field goes to a person, whatever the arithmetic says.

### Beyond OCR, and around the model's limits

- The model can tell that a page is not upright, but not which way to turn it. So the page is turned and the same yes/no question is asked again.
- Tilted pages are straightened, so that an amount is not paired with the label of the next row.
- Questions go to zoomed, overlapping halves of the page. If the first read saw a value that a zoomed read does not find, another part of the page is searched. An amount counts as not printed only after every half of every page has been searched.
- The model is asked to write names letter by letter and GSTINs character by character, so that rare names are not turned into likely ones and characters are not dropped.
- Asked for a GSTIN that a seller does not print, the model may offer the buyer's. So it is also asked whether the seller prints one at all.
- The local server keeps the state of a page image, so later questions on that page skip the image step ([check](docs/evidence/image-reuse.md)).
- "Not on the page" and "cannot be read" are kept apart, using the model's own abstention.
- The model is asked for sentences that tell the reader how to treat the document. Code decides which of them count, and the bill then goes to a person.

Prompts, their sources and what failed are in [bahi/extract/PROMPTS.md](bahi/extract/PROMPTS.md).

## How we evaluate

- **Our own set:** synthetic bills, 60 for development and 120 for test, with exact ground truth. Two layouts appear only in the test split. Pages are degraded (photo, photocopy, blur, low resolution, stamps).
- **A second test:** 120 other bills, 40 of them with two pages, made after the first test showed a fault there and read once after a second freeze. And 30 bills photographed with a phone from a screen.
- **Planted problems:** wrong total, bad GSTIN check digit, unregistered supplier, wrong tax type, blank number or date, not an invoice, hidden instruction, covered field. See the [data card](data/README.md).
- **Public sets:** CORD receipts, FATURA invoices, a synthetic Indian GST invoice set and its prompt-injection set. See [benchmarks/README.md](benchmarks/README.md).
- **Five systems:** Bahi; one Patram pass accepting everything; one pass with our checks; Tesseract with rules; the same with our checks.
- **Freeze before test** (git tag `freeze`): prompts, checks, thresholds, data and scoring are hashed before the test split is read. A later freeze is recorded with its reason and named under the tables. The second one is tagged `freeze-2`. [docs/protocol.md](docs/protocol.md) has the rules, everything that touched evaluation data before the freeze, and what changed after it.
- **Our server against the official code:** on the full weights, 19 of 21 answers were identical to those of BharatGen's own Transformers code. The other two had the same values in another layout. That is a small check, on three development bills ([details](docs/evidence/official-code.md)).

## Limits

- All the target bills in our results are synthetic. We have not measured accuracy on real clients' bills. We looked at a few real bills of our own in private; they are not published and not part of any result here.
- The set has few layouts, font "handwriting" and simulated damage. It has no discounts, cess, freight lines or reverse charge.
- English with a little Hindi only. At most three pages per bill. Bills wholly in an Indian script are out of scope.
- Accepted does not mean certain. Check the silent error rate above, and the failure list.
- **Totals on a second page** caused most of the first version's silent errors: both reads found no total, and two answers "not on the page" counted as agreement. The current version searches every page, and it made no such error on the second test. That test has 40 two-page bills and none of three pages. The app also asks a person when it finds no total; that guard is in none of the numbers above.
- Hidden instructions can be worded so that they pass, above all in Hindi written in Latin letters. The one on the photographed bills passed. The app has since had a second test for orders aimed at an AI, which is in none of the numbers above.
- A bill in the register can still fail to give credit, for example if the supplier has not reported it. Bahi does not check GSTR-2B.
- The model reads one request at a time. Speed was measured on one laptop and one rented GPU. Power was measured on the laptop only, and is for the whole of it.
- AI bill readers already exist, some at low cost. Bahi does not rest its case on price.

## Data and licences

| What | Source | Licence |
|---|---|---|
| Code | this repository | [Apache 2.0](LICENSE) |
| Synthetic bills and manifest (`data/target/`) | made by `data/gen/` | CC0 1.0 |
| Fonts: Noto Sans, Noto Sans Devanagari, Noto Sans Mono, Patrick Hand (on the made-up bills; the first and third, cut down to Latin letters, also in the app) | google/fonts | SIL OFL 1.1 |
| CORD v2 | `naver-clova-ix/cord-v2` | CC BY 4.0 |
| FATURA (Limam, Dhiaf, Kessentini) | Zenodo record 10371464 | CC BY 4.0 |
| Indian GST invoices and injection set (synthetic) | `Divya52/indian-gst-invoices` | CC BY 4.0 |
| Patram 1.5 weights | `bharatgenai/Patram1.5-7B` | Apache 2.0 |
| MLX 4-bit and 8-bit builds (third-party) | `marutichintan/Patram1.5-7B-mlx-*` | Apache 2.0 |

Benchmark images are downloaded, never redistributed. `benchmarks/labels/` holds our mapping of their test labels, with attribution. No real Aadhaar, PAN, bank or medical data is used.

## Repository map

| Path | Contents |
|---|---|
| `bahi/` | Model client, local server, extraction, checks, evaluation |
| `app/` | Review screen, batch processing, CSV export |
| `baselines/` | Tesseract and rules |
| `benchmarks/`, `data/` | Public benchmark adapters; synthetic bills and generator |
| `perf/` | Speed, power and cost: `uv run python -m perf.measure`, then `uv run python -m perf.cost` |
| `results/` | Recorded model outputs, decisions, tables |
| `docs/` | [Write-up](docs/writeup.md), [evaluation protocol](docs/protocol.md), [sources](docs/sources.md), evidence |
| `docs/video/` | Script and build of the demo video |
| `tests/` | `uv run pytest` |
