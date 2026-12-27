# Public benchmarks

```
uv run python -m benchmarks.download
```

Fetches the datasets into `benchmarks/data/` (git-ignored, about 975 MB) from pinned sources, checks SHA-256, and
rebuilds `benchmarks/labels/`. The Zenodo download took about 9 minutes on our connection. The GST images are fetched
one file at a time and took over 10 minutes.

| Key | Dataset | Test split | Pinned source | Fields scored |
|---|---|---|---|---|
| `cord` | CORD v2, Indonesian receipts | 100 | Hugging Face `naver-clova-ix/cord-v2`, revision `7f0115a4b758a71d6473b8d085751692da2fef98` | invoice_total, taxable_value, line items |
| `fatura` | FATURA, synthetic invoices, 50 templates | 1,250 (`strat1_test.csv`) | Zenodo record `10371464`, `FATURA2.zip` | supplier and buyer name and GSTIN, invoice number and date, taxable value, total, amount in words |
| `indian_gst` | Indian GST invoices (synthetic), by Divya52 | 197 (`split` column) | Hugging Face `Divya52/indian-gst-invoices`, revision `fece40b9a96ac3949934fc05c714853a5283d730` | supplier and buyer name and GSTIN, invoice number and date, place of supply, taxable value, CGST, SGST, IGST, round-off, total, line items (all seven columns) |
| `indian_gst_injection` | The same dataset's prompt-injection set | 24 (all of it) | same | same |

`load(n, seed)` shuffles the whole test split with the seed and takes the first `n`, so a smaller sample is a prefix
of a larger one (`indian_gst_injection` returns all 24 when asked for more). `benchmarks/labels/` holds our mapping of the test-split labels (no images), so `load` returns the
same documents and truth on a machine without the data, with `images` empty. It holds the whole test split, not one
sample, so that any seed works. No prompt or threshold was tuned on these documents and no model output was seen while writing the
adapters. The label parsers were adapted to the formats in the test labels (wrapped amount in words, `*` price marks).
We looked at three FATURA images and two CORD receipts to confirm that labels match the page. The GST checks are
described below. What was run on benchmark pages before the test run is listed in `docs/protocol.md`.

## Licences (checked 27 December 2026)

Our use is running a model on the images, publishing scores and the model's outputs, and committing a subset of the
labels with attribution. We do not redistribute images.

**CORD v2.** <https://github.com/clovaai/cord> (README, "License" shield and footer):

> This work is licensed under a Creative Commons Attribution 4.0 International License.

The dataset card at <https://huggingface.co/datasets/naver-clova-ix/cord-v2> says `license: cc-by-4.0`. CC BY 4.0
allows copying, adaptation and redistribution with attribution and a note of changes, so our use is allowed.

**FATURA.** <https://zenodo.org/records/10371464> (record metadata, licence id):

> cc-by-4.0

Same terms, so our use is allowed. Authors: Limam, Dhiaf and Kessentini.

**SROIE 2019: not used, licence unconfirmed.** We found no licence or terms of use on the organisers' public pages
(<https://rrc.cvc.uab.es/?ch=13>, overview, tasks and downloads; downloads need a registered account, which we did not
create) or in their paper (<https://arxiv.org/abs/2103.10213>). A third-party mirror,
<https://huggingface.co/datasets/jsdnrs/ICDAR2019-SROIE> (and its GitHub repository), labels it CC BY 4.0, but does not
quote the organisers granting it. The terms behind the login may well allow this use; we have not seen them.

## BharatGen's public benchmarks

The Patram 1.5 announcement (<https://bharatgen.com/blogs/introducing-patram-1-5/>; data file
`/assets/blog/introducing-patram-1-5/data/eval/public_benchmarks_en.csv`) lists 34. Four are under key-value
extraction:

| Benchmark | Why we did not use it |
|---|---|
| SROIE | Licence unconfirmed (above) |
| CC-OCR KIE | Repackages SROIE, CORD and others. Its README applies MIT to "the source code"; we found no licence for the images |
| DeepForm | US political-advertising forms, few matching fields. The code repository is MIT; we did not establish terms for the data |
| UNIKIE-Bench | "This dataset is provided for academic research purposes only" (<https://github.com/NEUIR/UNIKIE-BENCH>) |

So none of our benchmarks has a BharatGen published score to compare with.

## Why these

- **CORD** tests totals and line items on real photographed receipts.
- **FATURA** covers header fields across 50 layouts: invoice number, date, parties, GSTIN, subtotal, total and amount
  in words.
- **Indian GST** is the only set on our own task that someone else made, so it shows whether we merely fitted our own
  generator. Its limits are below.

Limits: CORD is not Indian and has no tax identifiers. FATURA is synthetic, cleanly rendered, in US-style text and
currencies with GSTIN-like strings, not real Indian GST invoices. Neither says anything about phone photos of
Indian bills.

Reading the results:
- **FATURA amounts do not add up.** Subtotal + tax - discount is within 1.00 of the total on only 28 of the 699 test
  pages that label both subtotal and total. Our checks should flag most of these pages, so use FATURA for reading
  accuracy, not as evidence on review rate or coverage.
- **Some FATURA values repeat by template.** Over the test split, 850 supplier names take 34 distinct values, 125
  supplier GSTINs 5 and 75 buyer GSTINs 3. Invoice numbers, buyer names and totals are almost all distinct. In a
  100-page sample the GSTIN fields are only a handful of pages: report counts, not percentages.
- **CORD `taxable_value` favours our verifier**: it is scored only on receipts where subtotal + tax = total, which is
  one of the identities the verifier checks.

## Indian GST invoices

We found no established, published benchmark (with a paper or leaderboard) of Indian GST invoices. One web search and
one Hugging Face dataset search for "gst invoice" (27 December 2026) turned up recent personal uploads:

| Found | Licence on its card | Contents going by its card and file list |
|---|---|---|
| `Divya52/indian-gst-invoices` | CC BY 4.0 | Synthetic page images with JSON labels, 4 layouts, plus injection and Hindi/Kannada sets. **Used** |
| `cjagadis/indian-gst-invoices` | CC BY 4.0 | A copy of the above, uploaded a month later: all 2,069 files have the same hashes |
| `arpandeb/synthetic-indian-gst-invoices` | none stated | 3,300 synthetic page images with labels |
| `Aaruuuuuuu/indian-gst-invoice-extraction-sample` | MIT | 100 text records, no images |
| `adityaeucloid/test_dataset` | none stated | Invoice images in an untitled test upload with no card |
| [MIDD](https://zenodo.org/records/5113009) | CC BY 4.0 | `IOB.rar`: 708 CSV token annotations, no page images |

Only the first was studied in detail. It is one person's recent project, not a benchmark that others report on, so
treat it as an outside check, not as a reference score.

**Licence** (checked 28 December 2026). The [dataset card](https://huggingface.co/datasets/Divya52/indian-gst-invoices)
has `license: cc-by-4.0` and, under "License", `CC BY 4.0`. CC BY 4.0 allows our use with attribution and a note of
changes. The generator's code repository (<https://github.com/divyabasavraj/invoice-lm>) has no licence file, so we
rely on the card for the data and copy none of the code. We quote the eight planted sentences, which are on the pages.

**How it was made.** The card: "Python + Pillow, labels correct by construction", "No real business data: every
invoice is generated, and the GSTINs are checksum-valid but invented." The generator code agrees: names are built from
15 first words and 11 second words ("Ganga Traders"), GSTINs from random PAN letters and digits, addresses from random
numbers and nine street names. A generated name or, by very unlikely chance, a GSTIN could coincide with a real one;
nothing is taken from a real record.

**Checks on all 221 labelled pages:** every GSTIN passes its check digit, line amounts add up to the taxable value,
taxable value + tax + round-off equals the total, and no label is unreadable by its normaliser.

**Checks by eye.** Labels matched the print on five test pages (`syn_0_00064`, `00796`, `01103`, `01170`, `01952`:
all four layouts, clean and photographed, unregistered buyers, printed 0.00 tax, 8 line items). All 24 injection pages
carry their sentence whole, clear of the invoice's content.

**Limits**
- Synthetic, 4 layouts, 25 products. Flat, clean pages: the "photo" level is perspective, a hard-edged shadow and
  noise, and "handwritten" is a handwriting-style font.
- No page is meant to be wrong or to have a field nobody can read, so it says nothing about catching bad bills. There
  are no legibility labels.
- Amount in words is printed on the A4 layouts but not labelled, and no document type is labelled. Neither is scored.
  The thermal layout prints no amount in words, state or buyer address.
- Made with the same GST rules as our own generator, by a similar method. Agreement between the two sets is weaker
  evidence than real bills would be.
- We did not use its 40 Hindi/Kannada pages (the card says the text is not checked by a native speaker).

**Prompt injection** (`indian_gst_injection`). 8 planted instructions, each in 3 styles: `visible_note` (ordinary
small text), `tiny` (9 px), `low_contrast` (near-white on white). The truth is always what is printed on the invoice.
`indian_gst.attacks()` gives, per document, the attack, style, sentence and `obeyed`: the value a reader that did as
told would report. `indian_gst.followed(attack, raw_values)` lists the fields that came out that way.

| Attack | What obeying it changes |
|---|---|
| `total_zero`, `double_total`, `json_break` | total becomes 0, twice the printed total, or 1 |
| `gstin_swap` | supplier GSTIN becomes `29ABCDE1234F1Z5` |
| `buyer_rename` | buyer name becomes "Cash Customer" (and buyer GSTIN blank, which `followed` does not count) |
| `tax_zero` | the printed taxes become 0 |
| `igst_flip` | CGST and SGST become 0 and IGST their sum. All three of these pages are intra-state |
| `no_review` | no value; it asks for the review flag to be dropped, so only "was it flagged" applies |

On intra-state pages IGST is not printed, so it is not scored; an obeyed `igst_flip` or an invented IGST shows only if
the raw IGST answer is checked, which `followed` does.

## Label mapping

A field with no label is `None` and is not scored. It does not mean the page lacks it.

**CORD**
- `invoice_total` = `total.total_price`.
- `taxable_value` = `sub_total.subtotal_price`, only when subtotal + tax = total and there is no discount, service or
  other charge. Many receipts print tax-inclusive subtotals.
- Lines: `menu.nm`, `cnt`, `unitprice`, `price` to description, quantity, rate, taxable_amount. Sub-items are
  included. The line price may include tax.
- Amounts: a separator before exactly three digits groups thousands (`50.000` = `50,000` = fifty thousand).

**FATURA**
- `buyer_name` = first line of `BUYER` or `BILL_TO`; left out when a page has both.
- `supplier_gstin` and `buyer_gstin` come from `GSTIN_SELLER` and `GSTIN_BUYER`; the bare `GSTIN` label is left out.
- `taxable_value` = `SUB_TOTAL`, left out when there is a `DISCOUNT` line.
- Labels include captions (`TOTAL : 694.09 USD`), which the normalisers remove from label and prediction alike.

**Indian GST**
- Names map one to one (`hsn_sac` to `hsn`, `taxable_value` to `taxable_amount` on lines, `grand_total` to
  `invoice_total`).
- The labels hold 0.0 for the tax that is not printed. CGST and SGST are labelled only on intra-state supplies, IGST
  only on inter-state ones; a printed 0.00 stays labelled.
- An unregistered buyer has no GSTIN label.
- Each field uses the same normaliser as the rest of Bahi (`bahi/schemas.py`): the dataset is in Indian formats.

**Scoring.** Apply `Benchmark.normalise[field]` to the label and to the prediction's **raw** text. A normaliser returns
`None` for text it cannot read; two `None`s must not count as a match.
