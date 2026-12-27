"""Turn printed text into comparable values. Shared by extraction, checks and scoring.

Every function returns ``None`` when the text cannot be read as that type. None
of them guess: a string that is not a date does not become one.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation

# GST state codes. 25 and 28 are superseded codes still seen on older GSTINs.
STATE_CODES = {
    "01": "jammu and kashmir", "02": "himachal pradesh", "03": "punjab", "04": "chandigarh",
    "05": "uttarakhand", "06": "haryana", "07": "delhi", "08": "rajasthan", "09": "uttar pradesh",
    "10": "bihar", "11": "sikkim", "12": "arunachal pradesh", "13": "nagaland", "14": "manipur",
    "15": "mizoram", "16": "tripura", "17": "meghalaya", "18": "assam", "19": "west bengal",
    "20": "jharkhand", "21": "odisha", "22": "chhattisgarh", "23": "madhya pradesh", "24": "gujarat",
    "25": "daman and diu", "26": "dadra and nagar haveli and daman and diu", "27": "maharashtra",
    "28": "andhra pradesh (old)", "29": "karnataka", "30": "goa", "31": "lakshadweep", "32": "kerala",
    "33": "tamil nadu", "34": "puducherry", "35": "andaman and nicobar islands", "36": "telangana",
    "37": "andhra pradesh", "38": "ladakh", "97": "other territory",
}
_STATE_ALIASES = {
    "orissa": "21", "pondicherry": "34", "uttaranchal": "05", "new delhi": "07", "nct of delhi": "07",
    "jammu & kashmir": "01", "andaman & nicobar islands": "35", "chattisgarh": "22", "tamilnadu": "33",
}
_STATE_BY_NAME = {v: k for k, v in STATE_CODES.items()} | _STATE_ALIASES

_MONTHS = {m: i + 1 for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split())}


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).strip()


def amount_paise(text) -> int | None:
    """'₹ 1,23,456.50' -> 12345650. Negative for a leading minus or brackets."""
    if text is None or isinstance(text, bool):
        return None
    if isinstance(text, (int, float)):
        text = repr(text)
    s = squash(str(text))
    s = re.sub(r"(?i)rupees|rs\.?|inr|₹|/-|/=", "", s).strip()
    s = re.sub(r"^\(\s*([-−–+])\s*\)", r"\1", s)   # Tally prints "(-) 0.40"
    negative = bool(re.fullmatch(r"\(.*\)", s)) or bool(re.match(r"^[-−–]", s)) or bool(re.search(r"\d\s*[-−–]$", s))
    s = re.sub(r"(?i)\b(dr|cr)\.?$", "", s.strip("()−–- ")).strip()
    s = re.sub(r"^\+\s*", "", s).replace(" ", "")
    if not re.fullmatch(r"\d[\d,]*(\.\d*)?|\.\d+", s):
        return None
    try:
        paise = (Decimal(s.replace(",", "")) * 100).quantize(Decimal(1))
    except InvalidOperation:
        return None
    return -int(paise) if negative else int(paise)


def decimal_str(text) -> str | None:
    """Quantities, unit rates and percentages: '18.0 %' -> '18', '2.50' -> '2.5'."""
    if text is None or isinstance(text, bool):
        return None
    if isinstance(text, (int, float)):
        text = repr(text)
    s = re.sub(r"(?i)rs\.?|inr|₹|%|/-", "", squash(str(text))).replace(",", "").strip()
    m = re.match(r"^(-?\d+(?:\.\d*)?|-?\.\d+)", s)
    if not m or re.search(r"\d", s[m.end():]):
        return None
    d = Decimal(m.group(1))
    out = format(d.normalize(), "f")
    return "0" if out in ("-0", "") else out


def iso_date(text) -> str | None:
    """Day-first, as Indian bills are written. '05/04/26' and '5-Apr-2026' -> '2026-04-05'."""
    if text is None:
        return None
    s = squash(str(text)).lower()
    s = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", s)
    m = re.search(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b", s)
    if m:
        y, mo, d = map(int, m.groups())
    else:
        m = re.search(r"\b(\d{1,2})\s*[-/. ]\s*(\d{1,2})\s*[-/. ]\s*(\d{4}|\d{2})\b", s)
        if m:
            d, mo, y = map(int, m.groups())
        else:
            m = re.search(r"\b(\d{1,2})\s*[-/., ]*\s*([a-z]{3,9})\s*[-/., ']*\s*(\d{4}|\d{2})\b", s)
            if m and m.group(2)[:3] in _MONTHS:
                d, mo, y = int(m.group(1)), _MONTHS[m.group(2)[:3]], int(m.group(3))
            else:
                m = re.search(r"\b([a-z]{3,9})\s*(\d{1,2})\s*,?\s*(\d{4})\b", s)
                if not m or m.group(1)[:3] not in _MONTHS:
                    return None
                mo, d, y = _MONTHS[m.group(1)[:3]], int(m.group(2)), int(m.group(3))
    if y < 100:
        y += 2000
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return None


def gstin(text) -> str | None:
    """Upper case, no spaces or punctuation. Validity is checked elsewhere, so a
    misprinted GSTIN is still read as printed."""
    if text is None:
        return None
    s = re.sub(r"(?i)^\s*gst\s*(in)?(\s*/\s*uin)?\s*(no\.?)?\s*[:\-]*\s*", "", squash(str(text)))
    s = re.sub(r"[^A-Za-z0-9]", "", s).upper()
    return s or None


def invoice_number(text) -> str | None:
    """Case and spaces do not matter; slashes, hyphens and leading zeros do."""
    if text is None:
        return None
    s = re.sub(r"\s+", "", squash(str(text))).upper().strip(".:#")
    return s or None


def name(text) -> str | None:
    """Business names: ignore case, spacing, punctuation and a leading 'M/s'."""
    if text is None:
        return None
    s = squash(str(text)).casefold()
    s = re.sub(r"^m\s*/\s*s\.?\s*", "", s)
    s = s.replace("&", " and ")
    s = "".join(c if (c.isalnum() or unicodedata.category(c).startswith("M")) else " " for c in s)
    s = re.sub(r"\bprivate\b", "pvt", re.sub(r"\blimited\b", "ltd", s))
    return squash(s) or None


# Superseded codes that name the same place as a current one.
_SAME_STATE = {"28": "37", "25": "26"}
# A number printed as the code of a state: '(29)', '29-', 'code: 29', '- 29' at the end.
_BESIDE_NAME = re.compile(r"\(\s*(\d{1,2})\s*\)|^\s*(\d{1,2})\s*[-–:]|\bcode\W*(\d{1,2})\b|[-–:]\s*(\d{1,2})\s*$")


def _contradicts(text: str, code: str) -> bool:
    """Whether the text also carries the code of a different state."""
    printed = {next(filter(None, m.groups())).zfill(2) for m in _BESIDE_NAME.finditer(text)} & STATE_CODES.keys()
    return any(_SAME_STATE.get(p, p) != _SAME_STATE.get(code, code) for p in printed)


def state_code(text) -> str | None:
    """'Karnataka (29)', '29-Karnataka', '29' and 'KARNATAKA' -> '29'. A name with
    another state's code beside it, 'Karnataka (27)', says two things and is not read."""
    if text is None:
        return None
    s = squash(str(text)).casefold()
    words = squash(re.sub(r"[^a-z& ]", " ", s))
    words = squash(re.sub(r"\b(state|code|place of supply|ut)\b", " ", words))
    by_name = _STATE_BY_NAME.get(words) or _STATE_BY_NAME.get(words.replace("&", "and"))
    if by_name is None and words:
        hits = {c for n, c in _STATE_BY_NAME.items() if re.search(rf"\b{re.escape(n)}\b", words)}
        if len(hits) == 1:
            by_name = hits.pop()
        elif len(hits) > 1:
            by_name = max(((n, c) for n, c in _STATE_BY_NAME.items() if n in words), key=lambda t: len(t[0]))[1]
    if by_name:
        return None if _contradicts(s, by_name) else by_name
    m = re.search(r"(?<!\d)(\d{1,2})(?!\d)", s)
    if m and not words:
        code = m.group(1).zfill(2)
        return code if code in STATE_CODES else None
    return None


_UNITS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen".split())}
_TENS = {w: (i + 2) * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
_TENS["fourty"] = 40
_SCALES = {"hundred": 100, "thousand": 1000, "lakh": 100_000, "lakhs": 100_000, "lac": 100_000, "lacs": 100_000,
           "crore": 10_000_000, "crores": 10_000_000, "million": 1_000_000}


def _words_to_int(words: list[str]) -> int | None:
    """None when the words do not make one number: 'Seventy Forty Eight' is a misreading, not 118."""
    total = current = 0
    last = None   # what the previous word of this group was
    for w in words:
        if w in _UNITS:
            if last == "unit" or (last == "tens" and not 0 < _UNITS[w] < 10):
                return None
            current, last = current + _UNITS[w], "unit"
        elif w in _TENS:
            if last in ("unit", "tens"):
                return None
            current, last = current + _TENS[w], "tens"
        elif w == "hundred":
            if last == "hundred":
                return None
            current, last = (current or 1) * 100, "hundred"
        elif w in _SCALES:
            total += (current or 1) * _SCALES[w]
            current, last = 0, "scale"
        else:
            return None
    return total + current if last else None


def words_paise(text) -> int | None:
    """'Rupees One Lakh Two Thousand and Fifty Paise Only' style amounts -> paise."""
    if text is None:
        return None
    s = squash(str(text)).casefold()
    s = re.sub(r"[^a-z ]", " ", s)
    words = [w for w in s.split() if w not in {"rupees", "rupee", "inr", "rs", "indian", "only", "and", "in", "words",
                                               "amount", "total", "invoice", "chargeable"}]
    if "paise" in words or "paisa" in words:
        i = words.index("paise") if "paise" in words else words.index("paisa")
        before, after = words[:i], words[i + 1:]
        if after:  # "... paise fifty"
            rupees, paise = _words_to_int(before), _words_to_int(after)
        else:
            # The paise number is the last one or two words before "paise". It is
            # only separable when the printed text has "and" or "rupees" there.
            head = tail = None
            for m in re.finditer(r"\b(?:rupees|and)\b", s):
                tail_words = s[m.end():].split()
                stop = next((k for k, w in enumerate(tail_words) if w in ("paise", "paisa")), None)
                if stop is not None and 0 < stop <= 2 and _words_to_int(tail_words[:stop]) is not None:
                    head, tail = s[:m.start()], tail_words[:stop]
            if tail is None:
                return None
            head_words = [w for w in head.split() if w in _UNITS or w in _TENS or w in _SCALES]
            rupees, paise = _words_to_int(head_words), _words_to_int(tail)
            if rupees is None:
                rupees = 0
        if rupees is None or paise is None or not 0 <= paise < 100:
            return None
        return rupees * 100 + paise
    rupees = _words_to_int(words)
    return None if rupees is None else rupees * 100


def hsn(text) -> str | None:
    if text is None:
        return None
    s = re.sub(r"\D", "", str(text))
    return s or None


def unit(text) -> str | None:
    if text is None:
        return None
    s = re.sub(r"[^a-z]", "", str(text).casefold())
    aliases = {"pcs": "pcs", "pc": "pcs", "piece": "pcs", "pieces": "pcs", "nos": "nos", "no": "nos", "number": "nos",
               "kgs": "kg", "kilogram": "kg", "kg": "kg", "ltr": "ltr", "litre": "ltr", "liter": "ltr", "ltrs": "ltr",
               "mtr": "mtr", "mtrs": "mtr", "metre": "mtr", "meter": "mtr", "boxes": "box", "bags": "bag",
               "hrs": "hrs", "hr": "hrs", "hours": "hrs", "hour": "hrs", "pkt": "pkt", "pkts": "pkt", "packet": "pkt"}
    return aliases.get(s, s) or None


DOC_TYPES = ("tax_invoice", "bill_of_supply", "other")


def doc_type(text) -> str | None:
    if text is None:
        return None
    s = re.sub(r"[^a-z]+", "_", str(text).casefold()).strip("_")
    if s in DOC_TYPES:
        return s
    if "bill_of_supply" in s:
        return "bill_of_supply"
    if any(k in s for k in ("challan", "quotation", "estimate", "proforma", "purchase_order", "receipt_voucher")):
        return "other"
    if "invoice" in s:
        return "tax_invoice"
    return None
