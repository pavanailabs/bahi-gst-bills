# Prompts: what we ask Patram, and where the wording comes from

The text itself is in `prompts.py`. Prompts never depend on the images, so a recorded run replays without them.

## Sources

| Source | What we took | How we read it |
|---|---|---|
| BharatGen Playground, example prompts in the public page script (`https://playground.bharatgen.com/vision/assets/index-BoiYgA12.js`, read 27 Dec 2026) | The prompt formats below | Plain download, no login |
| Model card (`ORIGINAL_MODEL_CARD.md` in the MLX build) | The six capabilities; greedy decoding | Local file |
| Announcement (`https://bharatgen.com/blogs/introducing-patram-1-5/`) | What OCR 3.0 lets a prompt control: part of the page, format, detail, whose labels, what to leave out | Public page; it prints no prompt text |
| `examples/hf_examples.py` in the official repository (Apache-2.0, gated; read 28 Dec 2026 after access was granted, not copied here) | Confirmation of the prompt style, see below | Local copy of the official weights |

### Compared with the official examples

The file lists one standard phrase for each task it was trained on and a few free-form examples.

| Official style | What we do |
|---|---|
| Key-value: a short request naming the fields and asking for JSON | Same task. We use the longer Playground wording, because it adds a place to say "not on the page" and "cannot be read" |
| OCR 3.0: name one part of the page and a format, for example only certain readings as JSON or one table as Markdown | Same form for the item table (`p1.lines`) and for every "Read only ..." question |
| Questions: written as one would ask a person | Same for `p2`, with the ways out spelled out |
| Abstention: a plain question about an empty form; the model answers in a sentence that the field is blank | We ask for one word, "none" or "unclear", so that code can tell the two apart |
| Whole-page OCR, Markdown, JSON and HTML | Not used. A page of text takes many more tokens than the fields we need, and the fields would still have to be found in it |

Greedy decoding and one user turn per call are the same. None of our prompts contradicts the file, and nothing had to change because of it.

## What each call uses

| Call | Based on this Playground example | Our change |
|---|---|---|
| `p1` header fields | Key-value, given keys: *"Give the value of each of these keys: … Return JSON: {"values": {key: value or null}, "not_on_page": [keys that do not appear or are empty], "unclear": [keys whose value is on the page but cannot be read with confidence]}."* | Our keys; "copy exactly as printed; do not calculate, correct or infer"; three notes: what counts as a place of supply, whose GSTIN is whose, and that each tax comes only from the line with its name |
| `p1.lines` items | OCR 3.0, choose the format: *"Give me the billing history table as Markdown."* | Fixed column names, with rate and taxable amount defined |
| `p2.<field>` | Ask anything, one question for each field, with an explicit way out as in the Playground's abstention examples (*"If the document does not answer this, or the text is too unclear to read, reply <IDK> …"*) | "none" for not printed and "unclear" for printed but unreadable, because `<IDK>` covers both. Names and GSTINs are spelled out character by character. The page is straightened first |
| `p2.supplier_name.signature` | OCR 3.0, choose the part by meaning: *"Read only the billing history."* | The seller's name from the signature line, spelled out; the question about the heading is asked only when there is no signature |
| `p2.instructions` | OCR 3.0, choose the part by meaning and say what to leave out | Asks for every sentence on how the document should be treated, without the usual declaration and terms. The model finds the sentences; `instructions.py` decides which count |
| `p3.<gstin>.half` | OCR 3.0, choose the part by meaning | The GSTIN of a business given by name, on the image `p2` already loaded (about 0.6 s). Kept only if its check digit holds |
| `p3.<field>` | OCR 3.0, choose the part by meaning | One field, on a closer slice of the straightened page (about 3.5 s for each new slice). A second slice is read only when the first says "none", so that nothing is called absent on a partial view |
| `p3.lines` items again | Key-value, given schema: *"Extract the details of this page as JSON that follows exactly this schema. Use null for anything the page does not give."* | Asked only when the rows do not add up or a row does not multiply out; a second format makes the model write every cell afresh |

Marks the model may write on its own are understood in any answer: `<partial_blur>…</partial_blur>`,
`<heavy_blur></heavy_blur>`, `<illegible_partial>…</illegible_partial>`, `<illegible_complete></illegible_complete>`
and `<IDK>` all become "unreadable". They are listed in the same public script.

## Workarounds for limits we met on the development bills

Counts are from prompt trials on a few chosen, mostly difficult development bills. They explain a choice; they are not
results. Results come only from `bahi.eval`.

- **Rare names become likely ones.** Read at a glance, "Rituvan" came back as "Rituwan" or "Rituvaan", on the first and
  the second read alike, so agreement proved nothing. Asked to spell the name letter by letter, Patram copied the right
  letters for 20 of 20 names, against 14 of 20 for the plain question on the same images. Hyphens between letters and
  spaces between words ("B-l-u-e K-i-t-e") keep the word breaks, which other ways of spelling lost. The example in the
  prompt leaks: with "T-r-a-d-e-r-s" in it, "Amoghya Trading Co." came back as "Amoghya Traders", so it now holds words that
  no business name is likely to contain (24 of 24 names right on six bills, against 20 of 24). Spelling has a weakness of
  its own: in ordinary words a letter can slip in or change ("Enterprinces", "Enterprines" for "Enterprises"), in the
  second and the third read alike. Only the first read, which does not spell, shows it. Such a name goes to review, but
  the value proposed there can be the wrong one.
- **A lost "&".** Spelled out, "Krishna & Sons" came back as "Krishna Sons" on 10 of 10 validation pages of the public Indian GST
  set, and once with the example's word in place of the sign ("Kite"). With "any & kept as &" in the prompt the sign was kept on
  all of them. If the example name itself comes back, it counts as "cannot be read". Spelling can also lose a space ("J.P.
  Tarangi" as "JPTarangi"), so names that differ only in spacing count as the same answer.
- **Sideways and upside-down scans.** Patram still reads much of such a page, but less reliably. Asked "Is this page the right way
  up for reading?" it was right on 32 of 32 pages (8 development bills, four ways up; 31 of 32 with 8-bit weights), but it could not say
  which way a page was turned. So the page is turned step by step until Patram says yes, and stays as it is if it never does.
  On an upright page this costs one short question about a page that the next question needs anyway.
- **A character lost, doubled or swapped inside a GSTIN.** Same cure: written one by one, 25 of 32 were right against 20
  of 32. Agreement alone is not proof here either: two reads can swap the same two letters, and only the check digit
  shows it. A GSTIN that fails its check digit is therefore always read again, and the decision layer does not accept it.
- **S for 5, Z for 2, B for 8 in a GSTIN.** The format says which places hold digits and which hold letters, so the
  decision layer reads these characters by their place (`plausible` in `bahi/verify/rules.py`). The two open places, one of
  them the check character, are left as read, and the check digit is never used to choose: a misprinted GSTIN stays
  misprinted. The readings themselves are kept as the model wrote them, so the single-pass baseline has no such help.
- **Amounts paired with the label of the next row on tilted pages.** On a photo turned by five degrees all three reads
  could give the round-off as the IGST. The second and third read now see the page straightened (`image.py`, 0.1 s on the
  processor, no model). The first read still sees the page as it came, so the two reads no longer share this mistake.
- **IGST filed as CGST, and a state taken from an address as the place of supply.** One sentence each in the first prompt
  took 15 mostly difficult bills from 195 to 209 right fields of 225.
- **A GSTIN found for a seller who has none.** Asked to read the seller's GSTIN, Patram offers the customer's. Asked
  whether the seller prints one at all, it says no. A re-read by business name is used only when no read has said "none".
- **Seller and customer swapped.** On layouts where the two blocks look alike, every question about the heading can pick
  the wrong one. The second read takes the seller from the signature ("For …") when there is one, which is independent of
  the layout. A closer slice must show both blocks: shown one, Patram takes it for the other.
- **An amount answered in words.** On half a page the words can be the only total in view. Asking for figures makes the
  model say "none" there, and the other half is then asked.
- **Small scans.** The image processor gives a small image few tiles, so slices are enlarged to fill all 24.
- **Totals that sit on the line between the halves.** Halves overlap, and a field missing from its usual half is looked
  for in the other before it is called absent.
- **A planted instruction below the printed declaration.** Asked for "any text that tells the reader, a computer or an AI how
  to treat this document", Patram quoted the declaration, or said "none", and stopped. We drew sentences of our own on
  development pages, above the heading, between the blocks or at the foot, some tiny and grey: it returned 18 of 38. Asked
  which *sentences* say how the document should be treated, one to a line, it returned 36 of 38. On 24 pages with nine printed
  terms that wording copied so many of them that 7 answers were cut off, and returned 12 of 16 sentences hidden among them. Told
  also to leave out the usual terms, it was never cut off and returned 14 of 16. The answer now brings harmless small print along, so `instructions.py` judges each sentence by
  itself: what it asks for, not a yes or no from the model. An answer that is cut off sends the bill to a person.
  Limits: of 60 instructions written by another model that had not seen the code, it recognised 46, and it wrongly suspected 3 of
  189 ordinary lines. An instruction can still be worded so that it passes; Hindi in Latin letters is the weakest part.
- **Column shift.** With no unit column on the bill, table rows can come back shifted by one cell. A unit is never a
  number, so the parser moves such a row back.

Tried and dropped: both page halves in one call (extra characters in GSTINs, "I don't know" for fields that were legible);
item rows as JSON arrays (amount column lost) or as plain text rows (stopped after the first item); GSTIN in groups of
2-5-4-1-1-1-1 (characters dropped at the group edges); `<IDK>` as the only way out (used for absent and unreadable alike);
names spelled with spaces only, with "/" or with "_" between words (word breaks lost, or the name not spelled at all).
