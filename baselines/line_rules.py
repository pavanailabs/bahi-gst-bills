"""Line items: find the table header, then sort each row's words into its columns.

If the header was not read, rows that look like bill rows by themselves are used. A page
with none is treated as a till receipt: one item per row that ends in an amount, above the totals.
"""

from __future__ import annotations

import re

from bahi.normalise import unit as canonical_unit
from bahi.schemas import LINE_FIELDS, LineItem

from .header_rules import amounts_in
from .layout import Cell, Row
from .tesseract_ocr import Word

# Checked in order: the first pattern that matches a heading word names the column.
_HEADINGS = (
    ("serial", r"^(s\.?n\.?o?|sr|sl|#|no)\.?$"),
    ("hsn", r"hsn|sac"),
    ("description", r"desc|particular|item|product|goods|service|details"),
    ("quantity", r"qty|quantity|qnty"),
    ("unit", r"^(unit|uom|per)\.?$"),
    ("rate", r"^(rate|price|mrp)\.?$|unit\s*price"),
    ("taxable_amount", r"taxable"),
    ("gst_rate", r"(gst|tax)\s*(%|rate)|^(gst|tax)\.?$|%"),
    ("tax_amount", r"cgst|sgst|igst"),
    ("amount", r"amount|amt|value|total"),
)
_END = re.compile(r"(?i)\b(sub[\s-]*total|total|taxable\s*(value|amount)|cgst|sgst|igst|round|amount\s*in\s*words|rupees|"
                  r"e\s*&\s*o\s*e|bank|declaration|terms)\b")
_UNIT_WORDS = {"pcs", "nos", "kg", "ltr", "mtr", "box", "bag", "hrs", "pkt", "set", "pair", "roll", "dozen", "job"}


def _column(word: str) -> str | None:
    text = re.sub(r"^[^\w#%]+|[^\w#%]+[A-Za-z]?$", "", word).lower()
    return next((name for name, pattern in _HEADINGS if text and re.search(pattern, text)), None)


def find_header_row(rows: list[Row]) -> tuple[int, list[tuple[str, int, int]]] | None:
    """(row index, [(column, x0, x1)]) for the first row that reads like a table header."""
    for i, row in enumerate(rows):
        columns: list[tuple[str, int, int]] = []
        for cell in row.cells:
            for w in cell.words:
                name = _column(w.text)
                prev = columns[-1] if columns else None
                close = bool(prev) and w.x0 - prev[2] < 1.2 * (w.y1 - w.y0)
                if close and (name is None or name == prev[0] or (prev[0], name) in _COMPOUND):
                    columns[-1] = (_COMPOUND.get((prev[0], name), prev[0]), prev[1], w.x1)
                elif name:
                    columns.append((name, w.x0, w.x1))
        names = {c[0] for c in columns}
        has_amount = names & {"amount", "taxable_amount", "rate"}
        if has_amount and len(names & {"description", "hsn", "quantity", "rate", "amount", "taxable_amount"}) >= 3:
            return i, columns
    return None


# Two heading words that name one column: "Taxable Value", "GST Rate", "Unit Price".
_COMPOUND = {
    ("taxable_amount", "amount"): "taxable_amount", ("gst_rate", "rate"): "gst_rate",
    ("tax_amount", "rate"): "gst_rate", ("tax_amount", "gst_rate"): "gst_rate", ("unit", "rate"): "rate",
    ("tax_amount", "amount"): "tax_amount", ("hsn", "hsn"): "hsn", ("description", "description"): "description",
}


def _split(words: list[Word], columns: list[tuple[str, int, int]]) -> dict[str, list[Word]]:
    """Each word goes to the column whose span it falls in; boundaries are midway between headings."""
    edges = [(a[2] + b[1]) / 2 for a, b in zip(columns, columns[1:])]
    names = [c[0] for c in columns]
    out: dict[str, list[Word]] = {}
    for w in words:
        i = sum((w.x0 + w.x1) / 2 > e for e in edges)
        name = names[i]
        # A long description runs past its heading; words are not numbers, so keep them with it.
        # A unit written after its number ("40 Nos") stays in the quantity column.
        if name in ("hsn", "quantity", "serial") and "description" in names[:i] \
                and re.fullmatch(r"[A-Za-z][A-Za-z.\-]*", w.text) \
                and not (name == "quantity" and (name in out or canonical_unit(w.text) in _UNIT_WORDS)):
            name = "description"
        # Quantities are right-aligned, often past their own heading and into the unit column.
        elif name == "unit" and "quantity" in names and "quantity" not in out and re.fullmatch(r"\d+(\.\d+)?", w.text):
            name = "quantity"
        out.setdefault(name, []).append(w)
    return out


def _item(cols: dict[str, list[Word]], has_taxable: bool) -> LineItem | None:
    text = {k: " ".join(w.text for w in v).strip(" |[]_") for k, v in cols.items()}
    money = amounts_in(cols.get("taxable_amount" if has_taxable else "amount", []))
    if not money:
        return None
    description = re.sub(r"^\W*\d{1,2}[.)|\]]?\s+(?=[A-Za-z])", "", text.get("description", ""))
    quantity = text.get("quantity", "")
    unit = text.get("unit")
    joined = re.match(r"^([\d.,]+)\s*([A-Za-z]+)\.?$", quantity)
    if joined:
        quantity, unit = joined.group(1), unit or joined.group(2)
    rates = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*%", text.get("gst_rate", ""))]
    raw = {
        "description": description or None,
        "hsn": (re.search(r"\b\d{4,8}\b", text.get("hsn", "")) or [None])[0],
        "quantity": quantity or None, "unit": unit or None,
        "rate": (amounts_in(cols.get("rate", [])) or [None])[-1],
        "taxable_amount": money[-1].raw,
        "gst_rate": f"{sum(rates):g}" if rates else text.get("gst_rate") or None,
    }
    raw["rate"] = raw["rate"].raw if raw["rate"] else None
    return LineItem(**{k: LINE_FIELDS[k](v) for k, v in raw.items()}, raw=raw)


# "3917 28 Mtr x 68.00 18% 1,904.00", with the description on the line above
_TIMES = re.compile(r"^\W*(?P<hsn>\d{4,8})?\D{0,3}?(?P<quantity>\d+(?:\.\d+)?)\s*(?P<unit>[A-Za-z]{2,6})?\.?\s+[xX×]\s+"
                    r"(?P<rate>[\d,]+(?:\.\d+)?)(?P<rest>.*)$")


def times_items(rows: list[Row]) -> list[tuple[LineItem, list[Word]]]:
    out = []
    for above, row in zip(rows, rows[1:]):
        m = _TIMES.match(row.text)
        if not m:
            continue
        values = amounts_in(Cell(row.words).after(m.start("rest")))
        gst = re.search(r"(\d+(?:\.\d+)?)\s*%", m.group("rest"))
        raw = {"description": above.text, "hsn": m.group("hsn"), "quantity": m.group("quantity"),
               "unit": m.group("unit"), "rate": m.group("rate"),
               "taxable_amount": values[-1].raw if values else None, "gst_rate": gst.group(1) if gst else None}
        out.append((LineItem(**{k: LINE_FIELDS[k](v) for k, v in raw.items()}, raw=raw), above.words + row.words))
    return out


def _wraps(item_words: list[Word], row: Row, columns: list[tuple[str, int, int]]) -> bool:
    """Is this row the rest of the item above: close under it and wholly in the description column?"""
    last = max(item_words, key=lambda w: w.y1)
    first = row.words[0]
    return (first.page == last.page and first.y0 - last.y1 < 1.5 * (last.y1 - last.y0)
            and set(_split(row.words, columns)) == {"description"})


def table_items(rows: list[Row], header: int, columns: list[tuple[str, int, int]]) -> list[tuple[LineItem, list[Word]]]:
    has_taxable = any(c[0] == "taxable_amount" for c in columns)
    out: list[tuple[LineItem, list[Word]]] = []
    for row in rows[header + 1:]:
        item = _item(_split(row.words, columns), has_taxable)
        if item and item.description and not _END.match(item.description):
            out.append((item, row.words))
        elif out and _END.search(row.text):
            break
        elif out and item is None and _wraps(out[-1][1], row, columns):
            last, words = out[-1]
            last.raw["description"] = f"{last.raw['description']} {row.text}"
            last.description = LINE_FIELDS["description"](last.raw["description"])
            words.extend(row.words)
    return out


# "2 7318 MS Hex Bolt M10 8 Kg 112.00 18% 896.00", with the HSN code before or after the description
_ROW = re.compile(r"^\W*(?:\d{1,2}\W+)?(?:(?P<hsn>\d{4,8})\W+)?(?P<description>[A-Za-z].*?)\W+(?:(?P<hsn2>\d{4,8})\W+)?"
                  r"(?:(?P<unit>[A-Za-z]{2,6})\W+)?(?P<quantity>\d+)\W+(?:(?P<unit2>[A-Za-z]{2,6})\W+)?"
                  r"(?P<rate>[\d,]+\.\d{2})\W+(?:(?P<gst_rate>\d{1,2})\s*%\W*)?(?P<taxable_amount>[\d,]+\.\d{2})\W*$")


def headless_items(rows: list[Row]) -> list[tuple[LineItem, list[Word]]]:
    out = []
    for row in rows:
        m = _ROW.match(row.text)
        if m and not _END.match(m["description"]):
            raw = {name: m[name] for name in ("description", "quantity", "rate", "gst_rate", "taxable_amount")}
            raw |= {"hsn": m["hsn"] or m["hsn2"], "unit": m["unit"] or m["unit2"]}
            out.append((LineItem(**{k: LINE_FIELDS[k](v) for k, v in raw.items()}, raw=raw), row.words))
    return out


def receipt_items(rows: list[Row]) -> list[tuple[LineItem, list[Word]]]:
    out = []
    for row in rows:
        if re.search(r"(?i)\b(sub[\s-]*total|total|jumlah)\b", row.text):
            break
        values = amounts_in(row.words)
        if not values or not re.search(r"[.,]\d{2,3}\)?$", values[-1].raw):
            continue
        name = re.match(r"^\W*(?:(\d{1,3})\s*[xX]?\s+)?(.*?[A-Za-z].*?)\s+(?:(\d{1,3})\s*[xX]?\s+)?(?:@?\s*[\d.,]+\s+)*"
                        r"(?:RM|Rp\.?|Rs\.?)?\s*\(?[\d.,]+\)?\W*[A-Z]?$", row.text)
        if not name or re.search(r"(?i)date|phone|\btel\b|gst|cash|change|invoice|bill\s*no", row.text):
            continue
        raw = {"description": name.group(2), "quantity": name.group(1) or name.group(3),
               "taxable_amount": values[-1].raw}
        out.append((LineItem(**{k: LINE_FIELDS[k](v) for k, v in raw.items()}, raw=raw), row.words))
    return out


def find_lines(rows: list[Row]) -> tuple[list[LineItem], float | None]:
    found = times_items(rows)
    if not found:
        header = find_header_row(rows)
        found = table_items(rows, *header) if header else headless_items(rows) or receipt_items(rows)
    confidence = min((w.conf for _, words in found for w in words), default=None)
    return [item for item, _ in found], confidence
