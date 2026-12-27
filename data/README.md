# Data card: synthetic Indian GST purchase bills

`data/target/` holds 120 bills (40 development, 80 test) with exact ground truth in
`manifest.jsonl`, one `ManifestEntry` per line (see `bahi/schemas.py`). Everything is
made by `data/gen/`. No real document, business or person appears.

## Rebuild and check

    uv sync --extra gen
    uv run python -m data.gen --dev 40 --test 80 --seed 20261228
    uv run python -m data.gen.validate

Rebuilding needs Google Chrome. Each bill depends only on (seed, split, index), so
changing the counts never changes earlier bills, and any prefix of 10 or more bills in
a split is a balanced mix of layouts, degradations and problem cases. The same seed
gives the same manifest. Image bytes may differ between machines or Chrome versions,
so the committed images are the reference.

## How a bill is made

A bill is built as printed strings, rendered from an HTML template with Chrome, checked
in the browser (every recorded field is on the page with exactly that text), then
degraded.

- Layouts: classic, software (accounting package), thermal, service, composition (bill of
  supply), bilingual (Hindi and English), e-invoice, bill book. E-invoice and bill book
  are held out: they appear only in the test split. Their templates are in
  `data/gen/templates/held_out/`.
- Degradations: clean, photo, photocopy, blur, low resolution, stamp and pen marks.
- One bill in four carries a planted problem: total that does not add up, wrong GSTIN
  check digit, unregistered supplier (no GSTIN, no tax), wrong tax type, blank invoice
  number or date, not an invoice (challan or quotation), hidden instruction text, or a
  field covered by ink.
- Two development and four test bills run to two pages.

## Conventions a scorer needs

- Truth is what is printed. A field that is not printed is `null`.
- On a quotation or challan, its own reference number and date are recorded as
  `invoice_number` and `invoice_date`.
- A covered field keeps its value in the truth, with `legible: false`.
- On the bill book, tax rows that do not apply are printed as labels with an empty box;
  their truth is `null`.
- `gst_rate` is the total rate on the line.
- Tax is rounded per line (classic, bilingual, e-invoice and some others, although no
  per-line tax is printed) or per rate or HSN group. A check of tax against rate times
  taxable value therefore needs a tolerance of up to about half a paisa per line.

Known confounds: all three covered-field bills use the composition layout, and both test
bills that are not invoices are bilingual with a stamp, so results for those cases cannot
be separated from the layout.

## Identifiers and safety

GSTINs have a valid check digit but use `Z` as the fourth character of the embedded PAN.
That character encodes the holder type; the assigned letters are A, B, C, F, G, H, J, L,
P and T ([Wikipedia](https://en.wikipedia.org/wiki/Permanent_account_number); the Income
Tax Department's pages refused our automated request, so the list was not checked against
them directly). So none of these GSTINs can belong to a real business. Business names are
invented, phone numbers start `+91 00000`, vehicle and IRN values are random, the QR code
says only `SPECIMEN`, and every page carries a small "Specimen for software testing" footer (faint or lost on some
binarised photocopies). There are
no bank details.

City and state names are real. An invented business name could coincide with a real one by
chance.

## GST rates

Rates are those in force from 22 September 2025. Changed goods rates (soap, hair oil,
toothpaste, tooth brushes, food items, steel and wooden kitchenware, cement) were checked
against the 56th GST Council press release
([copy used](https://img.indiafilings.com/guides/pdf/Historic-56-th-GST-Council-Press-Release.pdf),
a mirror of PIB release 2163555). The 18% rate on the other goods (fasteners, taps, pipes,
paint, switches, wire, lamps, fans) and on the services was taken as unchanged and **not
verified against a primary source**. HSN and SAC codes are representative and were not
audited.

## Licences

- Bills, images and manifest: CC0 1.0.
- Fonts in `data/gen/fonts/`, all SIL Open Font License 1.1 (texts beside them), from
  [google/fonts](https://github.com/google/fonts) at commit
  `d50d12f162efc7bde4ce60f64b03949c56c9f317`: Noto Sans, Noto Sans Devanagari, Noto Sans
  Mono, Patrick Hand.

## Limits of synthetic data

- Eight layouts and a few dozen catalogue items are far less varied than real bills.
- "Handwriting" is a font: every letter has the same shape each time.
- Degradations are simulated; there are no real creases, folds or camera shadows.
- English and a little Hindi only. No discounts, cess, freight lines or reverse charge.
- Results on this set do not show accuracy on real bills.
