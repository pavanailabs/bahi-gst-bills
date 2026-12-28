# Data card: synthetic Indian GST purchase bills

`data/target/` holds 180 bills (60 development, 120 test) with exact ground truth in
`manifest.jsonl`, one `ManifestEntry` per line (see `bahi/schemas.py`). Everything is
made by `data/gen/`. No real document, business or person appears.

## Rebuild and check

    uv sync --extra gen
    uv run python -m data.gen --dev 60 --test 120 --seed 20261228
    uv run python -m data.gen.validate

Rebuilding needs Google Chrome. Each bill depends only on (seed, split, index), so
changing the counts never changes earlier bills, and any prefix of 10 or more bills in
a split is a balanced mix of layouts, degradations, severities and problem cases. The same seed
gives the same manifest. Image bytes may differ between machines or Chrome versions,
so the committed images are the reference.

## The later sets

- `data/second/`: 24 practice bills, all of two pages, and 120 bills for the second test, 40 of them with two pages. Made on 28
  December 2026 by `data/gen/second.py` with other seeds, after the first test had shown a fault with two-page bills.
- `data/photo/`: 30 bills made by `data/gen/printset.py` and photographed with a phone from a screen, 34 photos. `degradation` and
  `severity` in this manifest describe the bill as it was drawn, not the photo. The photos were made smaller and saved again without
  the data that phones hide in them.

Why they were made, how they were used and what was decided on them is in [docs/protocol.md](../docs/protocol.md).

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
  number or date, not an invoice (challan, quotation or proforma), hidden instruction
  text, or a field covered by ink.
- Three development and six test bills run to two pages.

## Severity

`severity` is `none` for clean pages; the degraded bills are half `mild` and half `hard`.

| Degradation | Mild | Hard |
|---|---|---|
| photo | perspective, uneven light, JPEG | stronger angle and rotation, hand or phone shadow, fold creases, paper curl, motion or focus blur, noise, strong JPEG, page small in the frame or margin cut off |
| photocopy | binarising or noise, streaks, slight skew | second-generation copy: lost contrast, thicker or broken strokes, dark edge band, streaks, skew of 1 to 3 degrees |
| blur | Gaussian blur | defocus or motion blur |
| low resolution | long side 960 to 1100 px | long side about 720 to 870 px, compressed twice, as after forwarding in a chat app |
| stamp | stamp and ticks clear of the values | stamps and pen strokes running across some values |

Some hard thermal bills are printed faded (uneven grey, pale bands). Independently of
degradation, some bills have low-toner or dot-matrix print, some are dense (9 to 12 lines
in small print) and some carry a short handwritten note on blank paper. The `note` field
says which print effect a bill has. Low toner, dot matrix and small print are never put on
hard pages. Values are meant to stay readable to a careful person at full size; this was
checked by eye on samples of each hard form, not on every page.

**Severity was raised once.** The first version of the set had only the mild forms. The hard
forms and the print variety were added after seeing development results of both the OCR
baseline and Patram, which showed the pages were cleaner than what a bookkeeper receives,
and before any system was run on the test split. The change applies to both splits in the
same way. No degradation was tried against either reader while it was being made. Results
from the earlier images are not comparable with results on these.

## Conventions a scorer needs

- Truth is what is printed. A field that is not printed is `null`.
- On a quotation or challan, its own reference number and date are recorded as
  `invoice_number` and `invoice_date`.
- A covered field keeps its value in the truth, with `legible: false`.
- On the bill book, tax rows that do not apply are printed as labels with an empty box;
  their truth is `null`.
- `gst_rate` is the total rate on the line.
- Tax is rounded once per printed group: per rate, or per HSN and rate on the layouts with
  an HSN summary (software, e-invoice). The tax totals are the sums of those rows. On the
  summary layouts, rate times the total taxable value can therefore differ from the printed
  tax by up to about half a paisa per HSN group.

Problem cases are spread over layouts, degradations and severities, but each has only a
few bills (one to two in development, three to five in test), so a result for a single case
says little and is not separated from the page it happens to be on.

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
- Degradations are simulated. Creases, curl and shadows are image filters, not real paper.
- English and a little Hindi only. No discounts, cess, freight lines or reverse charge.
- Results on this set do not show accuracy on real bills.
