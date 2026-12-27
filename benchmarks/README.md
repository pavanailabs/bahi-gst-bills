# Public benchmarks

```
uv run python -m benchmarks.download
```

Fetches both datasets into `benchmarks/data/` (git-ignored, about 925 MB) from pinned sources, checks SHA-256, and
rebuilds `benchmarks/labels/`. The Zenodo download took about 9 minutes on our connection.

| Key | Dataset | Test split | Pinned source | Fields scored |
|---|---|---|---|---|
| `cord` | CORD v2, Indonesian receipts | 100 | Hugging Face `naver-clova-ix/cord-v2`, revision `7f0115a4b758a71d6473b8d085751692da2fef98` | invoice_total, taxable_value, line items |
| `fatura` | FATURA, synthetic invoices, 50 templates | 1,250 (`strat1_test.csv`) | Zenodo record `10371464`, `FATURA2.zip` | supplier and buyer name and GSTIN, invoice number and date, taxable value, total, amount in words |

`load(n, seed)` shuffles the whole test split with the seed and takes the first `n`, so a smaller sample is a prefix
of a larger one. `benchmarks/labels/` holds our mapping of the test-split labels (no images), so `load` returns the
same documents and truth on a machine without the data, with `images` empty. It holds the whole test split, not one
sample, so that any seed works. No prompt or threshold was tuned on these documents and no model output was seen while writing the
adapters. The label parsers were adapted to the formats in the test labels (wrapped amount in words, `*` price marks).
We looked at three FATURA images and two CORD receipts to confirm that labels match the page.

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

So neither of our benchmarks has a BharatGen published score to compare with.

## Why these two

- **CORD** tests totals and line items on real photographed receipts.
- **FATURA** is the closest openly licensed match to our header fields: invoice number, date, parties, GSTIN, subtotal,
  total and amount in words, across 50 layouts.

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
| `Divya52/indian-gst-invoices` | CC BY 4.0 | Synthetic page images with JSON labels, 4 layouts, plus injection and Hindi/Kannada sets |
| `cjagadis/indian-gst-invoices` | CC BY 4.0 | Same card text and file count as the one above |
| `arpandeb/synthetic-indian-gst-invoices` | none stated | 3,300 synthetic page images with labels |
| `Aaruuuuuuu/indian-gst-invoice-extraction-sample` | MIT | 100 text records, no images |
| `adityaeucloid/test_dataset` | none stated | Invoice images in an untitled test upload with no card |
| [MIDD](https://zenodo.org/records/5113009) | CC BY 4.0 | `IOB.rar`: 708 CSV token annotations, no page images |

We did not use them: they are not reference benchmarks that others report on, two have no licence, two have no images,
and the CC BY synthetic sets are the same kind of evidence as our own generated target set. We did not download their
images or check their labels.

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

**Scoring.** Apply `Benchmark.normalise[field]` to the label and to the prediction's **raw** text. A normaliser returns
`None` for text it cannot read; two `None`s must not count as a match.
