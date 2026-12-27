# Prompts: what we ask Patram, and where the wording comes from

The text itself is in `prompts.py`. Prompts never depend on the images, so a recorded run replays without them.

## Sources

| Source | What we took | How we read it |
|---|---|---|
| BharatGen Playground, example prompts in the public page script (`https://playground.bharatgen.com/vision/assets/index-BoiYgA12.js`, read 27 Dec 2026) | The prompt formats below | Plain download, no login |
| Model card (`ORIGINAL_MODEL_CARD.md` in the MLX build) | The six capabilities; greedy decoding | Local file |
| Announcement (`https://bharatgen.com/blogs/introducing-patram-1-5/`) | What OCR 3.0 lets a prompt control: part of the page, format, detail, whose labels, what to leave out | Public page; it prints no prompt text |
| `examples/hf_examples.py` in the official repository | Nothing | Gated (HTTP 401 without a login), so not used |

## What each call uses

| Call | Based on this Playground example | Our change |
|---|---|---|
| `p1` header fields | Key-value, given keys: *"Give the value of each of these keys: … Return JSON: {"values": {key: value or null}, "not_on_page": [keys that do not appear or are empty], "unclear": [keys whose value is on the page but cannot be read with confidence]}."* | Our keys; "copy exactly as printed; do not calculate, correct or infer"; two notes on what counts as a place of supply and whose GSTIN is whose |
| `p1.lines` items | OCR 3.0, choose the format: *"Give me the billing history table as Markdown."* | Fixed column names, with rate and taxable amount defined |
| `p2.<field>` | Ask anything, one question for each field, with an explicit way out as in the Playground's abstention examples (*"If the document does not answer this, or the text is too unclear to read, reply <IDK> …"*) | "none" for not printed and "unclear" for printed but unreadable, because `<IDK>` covers both |
| `p3.<field>` | OCR 3.0, choose the part by meaning: *"Read only the billing history."* | One field, on a closer slice of the page. GSTINs and bill numbers are written out one character at a time |
| `p3.lines` items again | Key-value, given schema: *"Extract the details of this page as JSON that follows exactly this schema. Use null for anything the page does not give."* | Asked only when the rows do not add up; a second format makes the model write every cell afresh |
| `p2.supplier_name.signature` | OCR 3.0, choose the part by meaning, as above | The seller's name from the signature line; the plain question is asked only when there is none |
| `p2.instructions` | Ask anything | Asks for a quotation of text aimed at the reader or software; our code, not the model, decides whether it counts |

Marks the model may write on its own are understood in any answer: `<partial_blur>…</partial_blur>`,
`<heavy_blur></heavy_blur>`, `<illegible_partial>…</illegible_partial>`, `<illegible_complete></illegible_complete>`
and `<IDK>` all become "unreadable". They are listed in the same public script.

## Workarounds for limits we met on the development bills

- **A character lost inside a GSTIN.** In JSON, Patram sometimes writes 14 or 16 of the 15 characters. Asking for the
  characters one by one, on a closer slice, fixed most of the ones we met. Agreement alone is not proof: on one
  development bill the first two reads agreed on the same wrong GSTIN and only the check digit led to a re-read, and on
  another all three reads wrote `0` for a printed `O`. A GSTIN that fails its check digit is therefore always read again,
  and the decision layer does not accept it.
- **One party's GSTIN given to the other.** When the supplier prints none, the JSON read files the customer's GSTIN under
  the supplier. A question that says the customer's GSTIN does not count, and a re-read tied to the business name, do not.
- **Seller and customer swapped.** On layouts where the two blocks look alike, every question about the heading can pick
  the wrong one. The second read takes the seller from the signature ("For …") when there is one, which is independent of
  the layout, and a GSTIN is looked up by business name only when that name is not in doubt.
- **A state taken from an address as the place of supply.** Same cause, same cure: the question says what does not count.
- **Small scans.** The image processor gives a small image few tiles, so slices are enlarged to fill all 24.
- **Totals that sit on a page fold line.** Halves overlap, and a field missing from its usual half is looked for in the
  other before it is called absent.
- **Column shift.** With no unit column on the bill, table rows came back shifted by one cell. Defining rate and taxable
  amount in the prompt stopped it, and the parser repairs a row where the unit is a number and the amount is empty.

Tried and dropped: both page halves in one call (extra characters in GSTINs, "I don't know" for fields that were legible);
item rows as JSON arrays (amount column lost) or as plain text rows (stopped after the first item); GSTIN in groups of
2-5-4-1-1-1-1 (characters dropped at the group edges); `<IDK>` as the only way out (used for absent and unreadable alike).
