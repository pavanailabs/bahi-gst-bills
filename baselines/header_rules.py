"""Regular expressions and layout heuristics for the header fields.

Each finder returns the words that carry a value, or None. Nothing is ever
computed or repaired from other fields: the answer is what was read.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from bahi import gstin as G
from bahi import normalise as N

from .layout import Cell, Row, below
from .tesseract_ocr import Word


@dataclass
class Found:
    raw: str
    words: list[Word]

    @property
    def confidence(self) -> float:
        return min(w.conf for w in self.words)


def found(words: list[Word], raw: str | None = None) -> Found:
    return Found(raw if raw is not None else " ".join(w.text for w in words), words)


# --- labels and what sits beside them ----------------------------------------


def labelled(rows: list[Row], pattern: str) -> Iterator[tuple[Cell, re.Match]]:
    for row in rows:
        for cell in row.cells:
            for m in re.finditer(pattern, cell.text, re.I):
                yield cell, m


def beside(rows: list[Row], cell: Cell, m: re.Match) -> Iterator[list[Word]]:
    """Places a label's value may sit: rest of its cell, cells to the right, cells below."""
    rest = cell.after(m.end())
    if rest:
        yield rest
    for other in rows[cell.row].cells:
        if other.x0 > cell.x1:
            yield other.words
    for other in below(rows, cell.x0, cell.x1, cell.row):
        yield other.words


# --- amounts -----------------------------------------------------------------

# 1,23,456.50 | 123456.50 | 45.000 (dot thousands on foreign receipts) | 450, with an optional sign
_AMOUNT = re.compile(
    r"(?<![\w.,/])(\(?\s?[-+]?\s?\)?\s?(?:\d{1,3}(?:[,.]\d{2,3})*[,.]\d{2,3}|\d+(?:\.\d{1,3})?))(?![\w%/]|[.,]\d|\s?%)")
_CURRENCY = re.compile(r"(?i)rs\.?(?=\s*[\d(-])|inr|rm(?=\s*\d)|rp\.?(?=\s*\d)|[₹$€£¥=:*]|/-")


def amounts_in(words: list[Word]) -> list[Found]:
    """Every money-like number in a run of words, left to right. Percentages are skipped."""
    text, spans = "", []
    for w in words:
        clean = _CURRENCY.sub(" ", re.sub(r"[@©®](?=\.\d)", "0", w.text)).rstrip("/|\\")
        if re.match(r"[.,]\d{2}(?!\d)", clean) and re.search(r"\d $", text):
            text = text[:-1]
        elif re.match(r"\d{2,3}(?!\d)", clean) and re.search(r"\d[.,] $", text):
            text = text[:-1]
        spans.append((len(text), len(text) + len(clean), w))
        text += clean + " "
    out = []
    for m in _AMOUNT.finditer(text):
        hit = [w for a, b, w in spans if a < m.end(1) and b > m.start(1)]
        out.append(Found(_point(m.group(1).strip()), hit or words))
    return out


def _point(raw: str) -> str:
    """Put back a decimal point that was read as a comma ("594,36") or lost ("(018"). Indian
    grouping never ends in two digits, and no printed amount starts with a zero otherwise."""
    raw = re.sub(r",(\d{2})(?=\)?$)", r".\1", raw)
    return re.sub(r"(?<![\d.,])0(\d{2})(?=\)?$)", r"0.\1", raw)


def _looks_like_money(f: Found) -> bool:
    return bool(re.search(r"[.,]\d{2,3}\)?$", f.raw))


def amount_for(rows: list[Row], pattern: str, *, skip: str | None = None) -> Found | None:
    """The amount for a label. The last matching label wins: summaries sit at the bottom.

    To the right on the same row is preferred; a label with nothing there may have
    its value underneath."""
    right, under = [], []
    for row_no, row in enumerate(rows):
        for cell in row.cells:
            m = re.search(pattern, cell.text, re.I)
            if not m or (skip and re.search(skip, row.text, re.I)):
                continue
            tail = cell.after(m.end()) + [w for c in row.cells if c.x0 > cell.x1 for w in c.words]
            values = amounts_in(tail)
            money = [v for v in values if _looks_like_money(v)]
            if values:
                right.append((money or values)[-1])
                continue
            for c in below(rows, cell.x0, cell.x1, row_no, depth=1):
                values = [v for v in amounts_in(c.words) if _looks_like_money(v)]
                if values:
                    under.append(values[-1])
    picks = right or under
    return picks[-1] if picks else None


# A column header such as "HSN | Taxable | CGST | SGST" is not a summary line.
_TABLE_HEADER = r"(?i)\b(hsn|sac)\b.*\b(rate|qty|taxable|cgst|amount)\b|\b(qty|quantity)\b.*\b(rate|price)\b"
_TAX_HEADER = _TABLE_HEADER + r"|cgst.*sgst"

TOTAL_LABELS = (
    r"grand\s*total|invoice\s*(total|value|amount)|total\s*invoice\s*(value|amount)|total\s*bill\s*amount",
    r"(net|total)\s*(amount\s*)?payable|amount\s*payable|net\s*amount|bill\s*(amount|total)|net\s*total|amount\s*due|balance\s*due|total\s*due",
    r"total\s*(amount|rs\.?|inr|sales)\b(?!.*(before|taxable))|total\s*amount\s*after\s*tax|round\w*\s*total",
)
_ANY_TOTAL = r"\btotal\b|\bjumlah\b"
_NOT_TOTAL = (r"(?i)sub[\s-]*total|total\s*(tax\b|taxable|qty|quantity|items?|gst|cgst|sgst|igst|savings?|discount|before)"
              r"|taxable|in\s*words|\b(cash|change|tunai|kembali)\b")


def invoice_total(rows: list[Row]) -> Found | None:
    """Specific labels first; a bare "Total" only when nothing better is on the page."""
    for label in TOTAL_LABELS:
        hit = amount_for(rows, label, skip=r"(?i)sub[\s-]*total|in\s*words|total\s*(tax\b|taxable)")
        if hit:
            return hit
    return amount_for(rows, _ANY_TOTAL, skip=_NOT_TOTAL)


def taxable_value(rows: list[Row]) -> Found | None:
    for label in (r"total\s*taxable\s*(value|amount|amt)?|taxable\s*(value|amount|amt)\s*(total)?",
                  r"(total|amount|value)\s*before\s*(tax|gst)|assessable\s*value",
                  r"sub[\s-]*total"):
        hit = amount_for(rows, label, skip=_TABLE_HEADER)
        if hit:
            return hit
    return None


def tax(rows: list[Row], kind: str) -> Found | None:
    word = {"cgst": r"c\s?[gq6]\s?s\s?t|central\s*(gst|tax)", "sgst": r"s\s?[gq6]\s?s\s?t|state\s*(gst|tax)|utgst",
            "igst": r"[il1|]\s?[gq6]\s?s\s?t|integrated\s*(gst|tax)"}[kind]
    return amount_for(rows, rf"(?<![a-z])({word})(?![a-z])", skip=_TAX_HEADER)


def round_off(rows: list[Row]) -> Found | None:
    return amount_for(rows, r"round(ed|ing)?[\s.-]*(off|of)\b|\brounding\b|\bR/?O(ff)?\b\.?(?=\s*[:(+-])")


# --- GSTIN -------------------------------------------------------------------

_TO_DIGIT = str.maketrans("OQDIL|ZSBGT", "00011125867")
_TO_LETTER = str.maketrans("012568", "OIZSGB")
_GSTIN_LABEL = r"g\s?s\s?t\s?(i\s?[nl]|no|reg\w*|number)?(\s*/\s*uin)?"


def fix_gstin(code: str) -> str:
    """Undo letter/digit confusions using only what each position must be.

    The check character is deliberately not used: a wrong one may be what is printed."""
    s = code.upper()
    if len(s) != 15:
        return s
    z = "Z" if s[13] == "2" else s[13]
    return (s[:2].translate(_TO_DIGIT) + s[2:7].translate(_TO_LETTER) + s[7:11].translate(_TO_DIGIT)
            + s[11].translate(_TO_LETTER) + s[12] + z + s[14])


_TWINS = {"0": "O", "O": "0", "1": "I", "I": "1"}


def _twin(code: str) -> str:
    """O and 0, I and 1 look the same in many fonts. In the check position only, take the one that fits."""
    other = code[:14] + _TWINS.get(code[14:], code[14:])
    return other if G.valid(other) and not G.valid(code) else code


def _gstin_in(text: str) -> str:
    """The GSTIN in a token, allowing for one stray glyph; "" if there is none."""
    tries = [text[-15:], text[:15]]
    if len(text) == 16 and text[13:15] in ("2Z", "Z2"):   # the fixed "Z" read twice
        tries.insert(0, text[:13] + "Z" + text[15:])
    if len(text) == 16:                                   # any other glyph read twice, if dropping it gives a valid number
        tries = [t for i in range(16) if G.valid(fix_gstin(t := text[:i] + text[i + 1:]))][:1] + tries
    return next((_twin(f) for f in map(fix_gstin, tries) if G.well_formed(f)), "")


def gstins(rows: list[Row]) -> list[tuple[Cell, Found]]:
    """Every GSTIN on the page, and badly formed ones that follow a GSTIN label."""
    out = []
    for row in rows:
        for cell in row.cells:
            tokens = [(re.sub(r"[^A-Za-z0-9]", "", re.sub(r"[@©®]", "0", w.text.split(":")[-1])), w) for w in cell.words]
            used: set[int] = set()
            for i in range(len(tokens)):
                for n in (1, 2, 3):
                    part = tokens[i:i + n]
                    joined = "".join(t for t, _ in part)
                    fixed = _gstin_in(joined)
                    if len(part) == n and not used & set(range(i, i + n)) and 15 <= len(joined) <= 20 and fixed:
                        out.append((cell, found([w for _, w in part], fixed)))
                        used |= set(range(i, i + n))
                        break
            if used:
                continue
            m = re.search(_GSTIN_LABEL + r"\s*[.:#-]*\s*(?=[A-Z0-9]*\d)([A-Z0-9]{12,17})\b", cell.text, re.I)
            if m:
                out.append((cell, found(cell.after(m.start(m.lastindex)), fix_gstin(m.group(m.lastindex)))))
    return out


# --- the two parties ---------------------------------------------------------

BUYER_ANCHOR = (r"\bbi[lt1i|]{1,3}(ed)?\s*t[oa0]\b|\bbuyer\b|\bsold\s*to\b|\bcustomer\b(?!\s*(care|copy|service))|\bconsignee\b"
                r"|\brecipient\b|details\s*of\s*rec\w+|\bship(ped)?\s*to\b|^\s*M\s*/\s*s\b|^\s*to\s*[:,]|\bparty\b")


def buyer_anchor(rows: list[Row]) -> tuple[Cell, re.Match] | None:
    hits = list(labelled(rows, BUYER_ANCHOR))
    billing = [h for h in hits if not re.match(r"(?i)ship|consignee", h[1].group())]
    return (billing or hits or [None])[0]


def parties_gstin(rows: list[Row]) -> tuple[Found | None, Found | None]:
    """(supplier, buyer), told apart by what the label says, then by position."""
    anchor = buyer_anchor(rows)
    supplier = buyer = None
    for cell, hit in gstins(rows):
        label = cell.text.lower()
        if re.search(r"buyer|customer|recipient|party|consignee|receiver", label):
            is_buyer = True
        elif re.search(r"supplier|seller|our\b", label):
            is_buyer = False
        else:
            is_buyer = bool(anchor) and _in_block(anchor[0], cell)
        if is_buyer:
            buyer = buyer or hit
        else:
            supplier = supplier or hit
    return supplier, buyer


def _in_block(anchor: Cell, cell: Cell) -> bool:
    """Under the buyer heading (or on its line) and in the same column."""
    height = anchor.height
    dy = cell.words[0].y0 - anchor.words[0].y0
    return (cell.words[0].page == anchor.words[0].page and -0.5 * height <= dy <= 9 * height
            and cell.x0 < max(anchor.x1, anchor.x0 + 12 * height) and cell.x1 > anchor.x0 - 2 * height)


_NOT_A_NAME = re.compile(
    r"(?i)invoice|bill\s*of\s*supply|challan|quotation|estimate|original|duplicate|cash\s*memo|gstin|gst\s*no|phone|"
    r"mobile|\bph\b|e-?mail|www\.|\bdate\b|\bstate\b|address|specimen|composition|subject\s*to|jurisdiction|"
    r"\birn\b|\back\b|\bto\s*:|bill\s*to|buyer|customer|\bpage\b|\breceipt\b|bill\s*no|\bcredit\b|\bdated\b|"
    r"\bterms\b|payment|dispatch|delivery\s*(place\s*)?(of\s*)?note|\bdue\b|authorised|signatory|^ref\b|\binv\b|place\s*of")
# "Ludhiana, Punjab", "10-Bihar" or a state alone: the end of an address. "Punjab Steel Traders" is a name.
_STATE = re.compile(r"(^|[,\-\d(]\s*)(" + "|".join(re.escape(s) for s in N.STATE_CODES.values() if s != "other territory")
                    + r")[\W\d]*$")
_ADDRESS = re.compile(r"(?i)\b(road|rd\.|street|st\.|nagar|floor|shop\s*no|plot|sector|lane|market|jalan|taman|pin)\b|\d{6}|\d{5}\s")
_BUSINESS = re.compile(r"(?i)\b(traders?|stores?|enterprises?|agencies|agency|industries|pvt|ltd|llp|co|company|"
                       r"solutions|services|mart|suppliers?|distributors?|works|associates|sdn|bhd|corporation|sons|brothers)\b")


def _name_words(words: list[Word]) -> list[Word]:
    """Drop the symbols and unreadable marks (logos, Devanagari) around a name."""
    keep = [w for w in words if (w.conf >= 0.3 or re.fullmatch(r"[A-Z][A-Za-z]{2,}", w.text)) and (re.search(r"[A-Za-z0-9]", w.text) or w.text == "&")]
    return keep if any(re.search(r"[A-Za-z]{2}", w.text) for w in keep) else []


def _wrapped(rows: list[Row], cell: Cell, limit: int) -> list[Word]:
    """A long letterhead name runs onto a second line in the same column and type size."""
    words = _name_words(cell.words)
    for row in rows[cell.row + 1:min(cell.row + 2, limit)]:
        for other in row.cells:
            more = _name_words(other.words)
            text = " ".join(w.text for w in more)
            if (more and abs(other.x0 - cell.x0) < 2 * cell.height and other.height > 0.85 * cell.height
                    and not re.search(r"\d|:|,", text) and not _NOT_A_NAME.search(text) and not _ADDRESS.search(text)):
                return words + more
    return words


def supplier_name(rows: list[Row]) -> Found | None:
    """The most prominent name-like text in the letterhead."""
    anchor = buyer_anchor(rows)
    limit = anchor[0].row if anchor else len(rows)
    best, best_score = None, 0.0
    for i, row in enumerate(rows[:max(4, min(limit, 12))]):
        for cell in row.cells:
            words = _name_words(cell.words)
            if not words or i >= limit:
                continue
            text = " ".join(w.text for w in words)
            if sum(c.isalpha() for c in text) < 5 or _STATE.search(text.casefold()) or _NOT_A_NAME.search(text) or ":" in text or sum(c.isalpha() for c in text) < 0.6 * len(text.replace(" ", "")):
                continue
            score = cell.height * (sum(w.conf for w in words) / len(words)) / (1 + 0.12 * i)
            score *= 1.4 if _BUSINESS.search(text) else 1.0
            score *= 0.6 if _ADDRESS.search(text) else 1.0
            if score > best_score:
                best, best_score = cell, score
    return found(_wrapped(rows, best, limit)) if best else None


def buyer_name(rows: list[Row]) -> Found | None:
    anchor = buyer_anchor(rows)
    if not anchor:
        return None
    cell, m = anchor
    places = [cell.after(m.end())] + [c.words for c in below(rows, cell.x0, cell.x1, cell.row, depth=3)]
    for words in places:
        text = " ".join(w.text for w in words)
        lead = re.match(r"(?i)^(\(?\s*(buyer|ship(ped)?\s*to|bill(ed)?\s*to)\b|details(\s*of)?|name\b|M\s*/\s*s\b|[:;\-–.,()_\s])*", text)
        rest = _name_words(Cell(words).after(lead.end())) if words else []
        text = " ".join(w.text for w in rest)
        if rest and not _STATE.search(text.casefold()) and not re.search(r"(?i)gstin|gst\s*no|address|state|place\s*of|phone|invoice|\bdate\b|bill\s*no", text):
            return found(rest, re.sub(r"[\s_.,:-]+$", "", text))
    return None


# --- invoice number, date, place of supply -----------------------------------

_NUMBER_LABELS = (
    r"(invoice|inv\.?|tax\s*invoice)\s*(no\b\.?|number\b|num\b|#)",
    r"(?<!way )(?<!way)\b(bill|memo|voucher)\s*(no\b\.?|number\b|#)",
    r"(receipt|challan|quotation|quote|estimate|document|doc\.?|serial|sl\.?)\s*(no\b\.?|number\b|#)",
    r"\binvoice\s*[:#]|\b(invoice|receipt)\b(?=\s*#)",
    r"\b(ref|reference)\b\.?\s*(no\b\.?|number\b|#)",
    r"(?<![a-z.] )(?<![a-z]\.)\bno\s*[.:]",
)
_DATE = re.compile(r"(?i)\b\d{4}[-/.]\d{1,2}[-/.]\d{1,2}\b|\b\d{1,2}\s?[-/.]\s?\d{1,2}\s?[-/.]\s?(\d{4}|\d{2})\b"
                   r"|\b\d{1,2}(st|nd|rd|th)?[\s\-./]*[a-z]{3,9}[\s\-.,/']*(\d{4}|\d{2})\b|\b[a-z]{3,9}\s\d{1,2},?\s\d{4}\b")


def invoice_number(rows: list[Row]) -> Found | None:
    for label in _NUMBER_LABELS:
        for cell, m in labelled(rows, label):
            if re.search(r"(?i)e-?way|\back\b|\birn\b|\bp\.?o\b|order|phone|a/c|account|gst", cell.text[:m.start()]):
                continue
            for words in beside(rows, cell, m):
                for w in words[:4]:
                    token = re.sub(r"^[^A-Za-z0-9]+|[^A-Za-z0-9]+$", "", w.text)
                    if re.search(r"\d", token) and not _DATE.fullmatch(token) and len(token) <= 20:
                        return found([w], token)
                    if re.search(r"[A-Za-z]{3}", token):
                        break   # another label, not the value
    return None


def date_in(words: list[Word]) -> Found | None:
    text = " ".join(w.text for w in words)
    for m in _DATE.finditer(text):
        if N.iso_date(m.group()):
            cell = Cell(words)
            hit = [w for w in cell.after(m.start())]
            return found(hit[:len(m.group().split())], m.group())
    return None


def invoice_date(rows: list[Row]) -> Found | None:
    other = r"(?i)\b(due|ack|po|order|delivery|lr|challan|e-?way|valid)\b[\s.]*(date|dt)?\W*$"
    for label in (r"(invoice|bill|inv\.?)\s*(date|dt\b\.?)|date\s*of\s*(invoice|issue)", r"\bdated?\b|\bdt\s*[.:]|\btarikh\b"):
        for cell, m in labelled(rows, label):
            if re.search(other, cell.text[:m.end()]):
                continue
            for words in beside(rows, cell, m):
                hit = date_in(words)
                if hit:
                    return hit
    for row in rows:
        if not re.search(r"(?i)\b(due|ack|valid)\b", row.text):
            hit = date_in(row.words)
            if hit:
                return hit
    return None


def place_of_supply(rows: list[Row]) -> Found | None:
    for cell, m in labelled(rows, r"place\s*[o0]f\s*supp?ly|(^\W*|/\s*)P\.?O\.?S\b\.?"):
        for words in beside(rows, cell, m):
            lead = re.match(r"^[\s:\-–.|]*", " ".join(w.text for w in words)).end()
            words = Cell(words).after(lead) if words else []
            text = " ".join(w.text for w in words).strip(" :-|")
            code = re.search(r"\(\s*(\d{2})\b", text)
            if len(text) > 1 and N.state_code(text):
                return found(words, text)
            if code and N.state_code(code.group(1)):
                return found(words, code.group(1))
    return None


# --- document type and amount in words ---------------------------------------

_TITLES = (r"delivery\s*challan|\bq\s?uotation\b|pro[\s-]*forma\s*invoice|\bproforma\b|purchase\s*order|\bestimate\b|receipt\s*voucher",
           r"bill\s*[o0]f\s*supply",
           r"tax\s*invoice|retail\s*invoice|\be-?invoice\b|\binvoice\b")


def doc_type(rows: list[Row]) -> Found | None:
    head = rows[:max(8, len(rows) // 3)]
    for scope in (head, rows):
        for pattern in _TITLES:
            for cell, m in labelled(scope, pattern):
                if not re.search(r"(?i)\bnot\s+a\b", cell.text[:m.start()]):
                    return found(cell.after(m.start())[:len(m.group().split())], m.group())
    return None


_NUMBER_WORD = (r"(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|fou?rty|fifty|"
                r"sixty|seventy|eighty|ninety|hundred|thousand|lakhs?|crores?)\b")


def amount_in_words(rows: list[Row]) -> Found | None:
    """The run of words ending in "only", which may wrap onto a second or third line."""
    start = rf"(?i)\b(rupees|inr|rs\.?)\b(?=\W*{_NUMBER_WORD})|\bin\s*words?\b\W*|\b{_NUMBER_WORD}(?=.*\bonly\b|\W+{_NUMBER_WORD})"
    for row_no, row in enumerate(rows):
        for cell in row.cells:
            m = re.search(start, cell.text)
            if not m:
                continue
            skip = m.end() if "words" in m.group().lower() else m.start()
            words = cell.after(skip) + [w for c in row.cells if c.x0 > cell.x1 for w in c.words]
            for nxt in rows[row_no + 1:row_no + 3]:
                if any(re.search(r"(?i)\bonly\b", w.text) for w in words):
                    break
                words += [w for c in nxt.cells if c.x0 < cell.x1 and c.x1 > cell.x0 - 40 for w in c.words]
            text = " ".join(w.text for w in words)
            end = re.search(r"(?i)\bonly\b", text)
            if end:
                text = text[:end.end()]
                words = words[:len(text.split())]
            text = re.sub(r"(?i)^\W*(amount|rupees\s*)?in\s*words?\W*", "", text).strip(" :-.")
            if words and re.search(rf"(?i)\b{_NUMBER_WORD}", text):
                return found(words, text)
    return None


def find_header(rows: list[Row]) -> dict[str, Found | None]:
    supplier_gstin, buyer_gstin = parties_gstin(rows)
    return {
        "doc_type": doc_type(rows), "supplier_name": supplier_name(rows), "supplier_gstin": supplier_gstin,
        "invoice_number": invoice_number(rows), "invoice_date": invoice_date(rows), "buyer_name": buyer_name(rows),
        "buyer_gstin": buyer_gstin, "place_of_supply": place_of_supply(rows), "taxable_value": taxable_value(rows),
        "cgst": tax(rows, "cgst"), "sgst": tax(rows, "sgst"), "igst": tax(rows, "igst"), "round_off": round_off(rows),
        "invoice_total": invoice_total(rows), "amount_in_words": amount_in_words(rows),
    }
