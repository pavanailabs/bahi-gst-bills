"""Read one bill with Patram: two independent reads, and a third where they differ.

p1    the whole page, all fields in one JSON answer, then the item table
p2    one plain question per field, on zoomed overlapping halves of the straightened page
p3    a closer look, only at what p1 and p2 do not settle

Nothing here decides what to trust. That is the job of ``bahi.verify``.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from decimal import Decimal

from .. import gstin
from ..client import CallTag, PatramError, Response
from ..schemas import (FIELD_NAMES, FIELDS, LINE_FIELDS, CallInfo, Extraction, LineItem, LinesReading, Reading, Reason,
                       State)
from ..verify.rules import CALL_FAILED, plausible, rows_multiply, spaceless
from . import parse, prompts
from .image import slice_of, straighten, turned
from .instructions import suspicious_quote

# Parts of the page height. Neighbours overlap, so a line cut at one edge is whole in the next.
HALVES = {"top": (0, 0.55), "bottom": (1 - 0.55, 1)}
# The first close-up of the top keeps seller and customer both in view: shown one, Patram takes it for the other.
CLOSE_UPS = {"top": ((0, 0.45), (0.25, 0.6)), "bottom": ((0.4, 0.78), (0.65, 1))}
EQUATION = ("taxable_value", "cgst", "sgst", "igst", "round_off")     # these sum to the total
AMOUNTS = (*EQUATION, "invoice_total", "amount_in_words")


def extract_bill(client, doc_id: str, corpus: str, images: list[bytes], *, fields: Sequence[str] = FIELD_NAMES,
                 lines: bool = True, every_page: bool = True) -> Extraction:
    """``every_page=False`` is the first version, which our first test was run with. The two differ only on
    bills of more than one page: see ``search_every_page``."""
    fields = [f for f in FIELD_NAMES if f in fields]
    out = Extraction(doc_id, corpus, client.model_id, {f: [] for f in fields})

    def ask(pass_id: str, pages: list[bytes], prompt: str, max_tokens: int) -> Response:
        r = client.read(pages, prompt, max_tokens, CallTag(corpus, doc_id, pass_id))
        out.calls.append(CallInfo(pass_id, r.latency_s, r.prompt_tokens, r.completion_tokens, r.finish_reason, r.cached))
        if r.finish_reason == "length":
            out.errors.append(f"{pass_id}: answer cut off at {max_tokens} tokens")
        return parse.align(r)

    def ask_more(pass_id: str, pages: list[bytes], prompt: str, max_tokens: int) -> Response | None:
        """After the first read a failed call costs its own answer, not the bill. The error
        names no cause, because a replay, with nothing recorded, must report the same."""
        try:
            return ask(pass_id, pages, prompt, max_tokens)
        except PatramError:
            out.errors.append(f"{pass_id}: {CALL_FAILED}")
            return None

    images = right_way_up(ask_more, images)
    upright = [straighten(b) for b in images]
    if fields:
        answer = ask("p1", images, prompts.header(fields), prompts.P1_MAX_TOKENS)
        for name, reading in read_header(answer, fields, out.errors).items():
            out.readings[name].append(reading)
    if lines:
        answer = ask("p1.lines", images, prompts.LINES, prompts.LINES_MAX_TOKENS)
        out.lines.append(read_lines(answer, "p1", out.errors))
        if not lines_add_up(out.lines[0].items, out.readings):
            if answer := ask_more("p3.lines", upright, prompts.LINES_AGAIN, prompts.LINES_MAX_TOKENS):
                out.lines.append(read_lines(answer, "p3", out.errors))
    quoted = ask_more("p2.instructions", images, prompts.INSTRUCTIONS, prompts.INSTRUCTIONS_MAX_TOKENS)
    if quoted and suspicious_quote(quoted.text):
        out.notices.append(Reason.INJECTION_SUSPECTED)
    elif quoted and quoted.finish_reason == "length":
        out.errors.append(f"p2.instructions: {CALL_FAILED}")     # the rest of the small print is unread, so a person looks
    elsewhere = {} if every_page and len(images) > 1 else None
    found = second_read(ask_more, upright, fields, out, elsewhere)
    third_read(ask_more, upright, found, out, elsewhere or {})
    return out


def right_way_up(ask: Callable, images: list[bytes]) -> list[bytes]:
    """Turn pages that were scanned sideways or upside down. The first question costs little, because the
    next one reads the same page. A page is only turned if Patram says that the turned copy is upright."""
    def upright(pass_id: str, pages: list[bytes]) -> bool | None:
        answer = ask(pass_id, pages, prompts.RIGHT_WAY_UP, prompts.RIGHT_WAY_UP_MAX_TOKENS)
        return None if answer is None else not answer.text.strip().lower().startswith("no")

    if upright("p1.upright", images) is not False:
        return images
    out = list(images)
    for i, page in enumerate(images):
        if len(images) > 1 and upright(f"p1.upright.{i}", [page]) is not False:
            continue
        for degrees in (90, 270, 180):
            copy = turned(page, degrees)
            if upright(f"p1.upright.{i}.{degrees}", [copy]):
                out[i] = copy
                break
    return out


def second_read(ask: Callable, images: list[bytes], fields: list[str], out: Extraction,
                elsewhere: dict[str, list[bytes]] | None = None) -> dict[str, str]:
    """Ask each question on the half of the page where such things usually are, and
    on the other half when p1 saw a value that this one does not have. Parties and
    dates are looked for on the first page, totals on the last; the second try takes
    in the other pages of the bill too. Returns the half each reading came from.

    With ``elsewhere``, an amount that is not on the lower half of the last page is looked for on all
    the others, whatever p1 said. It is filled with the slices to look at closely for what turned up."""
    found = {}
    signed = None
    for usual, other in (("bottom", "top"), ("top", "bottom")):
        page = images[:1] if usual == "top" else images[-1:]
        mine = [f for f in fields if (f in prompts.TOP) == (usual == "top")]
        half = [slice_of(b, *HALVES[usual]) for b in page]
        if usual == "bottom" and "supplier_name" in fields:
            signed = signature(ask, half)
        missed = {}
        for name in mine:
            found[name] = usual
            if name == "supplier_name" and signed:
                out.readings[name].append(signed)
                continue
            reading = ask_field(ask, f"p2.{name}", half, name, prompts.question(name))
            if reading is None:
                continue
            seen_before = out.readings[name][0].state == State.PRESENT
            if reading.state == State.ABSENT and (seen_before or (elsewhere is not None and usual == "bottom")):
                missed[name] = reading
            else:
                out.readings[name].append(reading)
        if elsewhere is not None and usual == "bottom":
            elsewhere |= search_every_page(ask, images, missed, out)
            continue
        half = [slice_of(b, *HALVES[other]) for b in page] if missed else []
        half = half + images[1:] if usual == "top" else images[:-1] + half
        for name, first in missed.items():
            reading = ask_field(ask, f"p2.{name}.{other}", half, name, prompts.question(name))
            if reading is None or reading.state == State.ABSENT:
                reading = first
            else:
                found[name] = other
            out.readings[name].append(reading)
    return found


def search_every_page(ask: Callable, images: list[bytes], missed: dict[str, Reading], out: Extraction) -> dict[str, list[bytes]]:
    """On a bill of several pages the totals can stand at the top of the last page, or on an earlier page with
    only the terms of sale after them. "Not on the page" counts as an answer only once every half of every page
    was searched. Returns, for each amount that turned up, the slices on which to look closer."""
    before = images[:-1]
    places = (("upper", [slice_of(images[-1], *HALVES["top"])], lambda: [slice_of(images[-1], *s) for s in CLOSE_UPS["top"]]),
              ("before", [slice_of(b, *HALVES[h]) for b in before for h in ("top", "bottom")],
               lambda: [slice_of(b, *s) for b in reversed(before) for h in ("bottom", "top") for s in CLOSE_UPS[h]]))
    left, turned_up = dict(missed), {}
    for tag, halves, close_ups in places:
        slices = None
        for name in list(left):
            reading = ask_field(ask, f"p2.{name}.{tag}", halves, name, prompts.question(name))
            if reading is None or reading.state == State.ABSENT:
                continue
            slices = slices or close_ups()
            out.readings[name].append(reading)
            turned_up[name] = slices
            del left[name]
    for name, reading in left.items():
        out.readings[name].append(reading)
    return turned_up


def signature(ask: Callable, half: list[bytes]) -> Reading | None:
    """The seller as the signature names it, or None on a bill that nobody signs for."""
    reading = ask_field(ask, "p2.supplier_name.signature", half, "supplier_name", prompts.signature())
    if reading is None or reading.state != State.PRESENT:
        return None
    reading.raw = re.sub(r"^\W*for\W+", "", reading.raw, flags=re.I)
    reading.value = FIELDS["supplier_name"].normalise(reading.raw)
    return reading if reading.value else None


def third_read(ask: Callable, images: list[bytes], found: dict[str, str], out: Extraction,
               elsewhere: dict[str, list[bytes]]) -> None:
    """Look closer at what the first two reads leave open. If the amounts then do
    not add up, look again at every amount: is it the bill, or our reading?"""
    unsettled = [f for f, r in out.readings.items() if is_open(f, r)]
    unsettled = [f for f in unsettled if not (f in prompts.PARTY and gstin_by_name(ask, images, f, found, out))]
    look_closer(ask, images, unsettled, found, out, elsewhere)
    if not adds_up(out.readings):
        read_twice = [f for f in AMOUNTS if f in found and all(r.pass_id != "p3" for r in out.readings[f])]
        look_closer(ask, images, read_twice, found, out, elsewhere)


def gstin_by_name(ask: Callable, images: list[bytes], name: str, found: dict[str, str], out: Extraction) -> bool:
    """Ask for the GSTIN by the name of the business, on the same half as before. The image is
    already loaded, so this costs a tenth of a closer look, and a valid check digit settles it."""
    party = business(name, out.readings)
    if party is None or found[name] != "top":
        return False
    half = [slice_of(images[0], *HALVES["top"])] if images else []
    reading = ask_field(ask, f"p3.{name}.half", half, name, prompts.closer(name, party))
    if reading is None or not gstin.valid(plausible(name, reading.value)):
        return False
    out.readings[name].append(reading)
    return True


def look_closer(ask: Callable, images: list[bytes], fields: list[str], found: dict[str, str], out: Extraction,
                elsewhere: dict[str, list[bytes]]) -> None:
    for name in fields:
        # A slice without the amount says nothing against the read that saw it, so only a value is kept. If none
        # comes, the first two reads still differ and a person decides.
        for n, close_up in enumerate(elsewhere.get(name, []), 1):
            reading = ask_field(ask, f"p3.{name}.elsewhere.{n}", [close_up], name, prompts.closer(name, None))
            if reading and reading.state != State.ABSENT:
                out.readings[name].append(reading)
                break
    fields = [f for f in fields if f not in elsewhere]
    pages = {"first": images[:1], "last": images[-1:], "any": images}
    for half, slices in CLOSE_UPS.items():
        for where in pages:
            names = [f for f in fields if found[f] == half and usual_page(f, half) == where]
            for i, limits in enumerate(slices, 1):
                close_up = [slice_of(b, *limits) for b in pages[where]] if names else []
                left = []
                for name in names:
                    prompt = prompts.closer(name, business(name, out.readings))
                    reading = ask_field(ask, f"p3.{name}.{i}", close_up, name, prompt)
                    if i < len(slices) and (reading is None or reading.state == State.ABSENT):
                        left.append(name)
                    elif reading:
                        out.readings[name].append(reading)
                names = left


def usual_page(name: str, half: str) -> str:
    """The page to look at closely, unless p2 had to search the whole bill for the field."""
    if (name in prompts.TOP) != (half == "top"):
        return "any"
    return "first" if half == "top" else "last"


def business(name: str, readings: dict[str, list[Reading]]) -> str | None:
    """Whose GSTIN is meant, if both reads agree on the name and neither gives it to the other party.
    Not when a read found no GSTIN: asked for that of a named business, Patram offers the other's."""
    own, other = prompts.PARTY.get(name), prompts.PARTY.get({"supplier_gstin": "buyer_gstin"}.get(name, "supplier_gstin"))
    if own not in readings or is_open(own, readings[own]) or any(r.state == State.ABSENT for r in readings[name]):
        return None
    party = readings[own][0]
    return None if party.value in [r.value for r in readings.get(other, [])] else party.raw


def is_open(name: str, readings: list[Reading]) -> bool:
    """Whether the first two reads leave the field unsettled, or there was only one."""
    if len(readings) < 2:
        return True
    first, second = readings[:2]
    value = plausible(name, first.value)
    if first.state != second.state or spaceless(value) != spaceless(plausible(name, second.value)):
        return True
    if first.state != State.PRESENT:
        return False
    # Two reads can drop the same character, so a GSTIN that fails its check digit is read again.
    return value is None or (name in prompts.PARTY and not gstin.valid(value))


def adds_up(readings: dict[str, list[Reading]]) -> bool:
    """Whether the amounts that two passes agree on are consistent. Unknown counts as yes."""
    settled = {}
    for name in AMOUNTS:
        answers = [(r.state, plausible(name, r.value)) for r in readings.get(name, []) if r.state != State.UNREADABLE]
        twice = [a for a in answers if answers.count(a) > 1]
        if twice:
            settled[name] = twice[0][1]
    total, words = settled.get("invoice_total"), settled.get("amount_in_words")
    if total is None:
        return True
    if words is not None and words != total:
        return False
    parts = [settled.get(f, "open") for f in EQUATION]
    return parts[0] is None or "open" in parts or sum(p or 0 for p in parts) == total


def lines_add_up(items: list[LineItem], readings: dict[str, list[Reading]]) -> bool:
    """Whether each row multiplies out and the rows sum to the taxable value, or on a bill without
    tax to the total. When there is nothing to compare with, there is no reason to doubt them."""
    def value(name: str) -> int | None:
        return readings[name][0].value if name in readings else None

    target = value("taxable_value")
    if target is None and all(f in readings and readings[f][0].state == State.ABSENT for f in ("cgst", "sgst", "igst")):
        total = value("invoice_total")
        target = None if total is None else total - (value("round_off") or 0)
    return rows_multiply(items) and (target is None or sum(i.taxable_amount or 0 for i in items) == target)


def ask_field(ask: Callable, tag: str, pages: list[bytes], name: str, prompt: str) -> Reading | None:
    """None when the call failed, which says nothing about the page."""
    answer = ask(tag, pages, prompt, prompts.QUESTION_MAX_TOKENS)
    if answer is None:
        return None
    text = answer.text.strip()
    at = answer.text.find(text)
    return reading_of(tag.split(".")[0], name, parse.Scalar(text, at, at + len(text)), answer)


# --- From answers to readings ------------------------------------------------------

_ABSENT = re.compile(r"(none|null|n/?a|nil|not (printed|given|present|available|mentioned|applicable|on (the )?page)|-+)\.?", re.I)
_UNCLEAR = re.compile(r"(unclear|unreadable|illegible|not (readable|legible))\.?", re.I)


def reading_of(pass_id: str, name: str, cell: parse.Scalar, answer: Response) -> Reading:
    """One answer as a reading. Absent, unreadable and unparsed are kept apart."""
    confidence = answer.span_confidence(cell.start, cell.end)
    if cell.text is None:
        return Reading(pass_id, State.ABSENT, None, None, confidence)
    text, doubtful = parse.doubt(cell.text)
    if doubtful or _UNCLEAR.fullmatch(text or ""):
        return Reading(pass_id, State.UNREADABLE, None if _UNCLEAR.fullmatch(text or "") else text, None, confidence)
    if text is None:
        return Reading(pass_id, State.ABSENT, "", None, confidence)
    if _ABSENT.fullmatch(text) or (name in prompts.PARTY and not re.search(r"\d", text)):
        return Reading(pass_id, State.ABSENT, None if _ABSENT.fullmatch(text) else text, None, confidence)
    if name in prompts.PARTY.values():
        text = parse.unspell(text)
        if text.casefold() == prompts.EXAMPLE_NAME:
            return Reading(pass_id, State.UNREADABLE, None, None, confidence)
    elif name in prompts.PARTY or all(len(part) == 1 for part in text.split()):     # spelled with spaces
        text = "".join(text.split())
    return Reading(pass_id, State.PRESENT, text, FIELDS[name].normalise(text), confidence)


def read_header(answer: Response, fields: list[str], errors: list[str]) -> dict[str, Reading]:
    data = parse.read_object(answer.text)
    values = data.get("values") if isinstance(data.get("values"), dict) else data
    unclear, not_there = (
        {c.text for c in data[k] if isinstance(c, parse.Scalar)} if isinstance(data.get(k), list) else set()
        for k in ("unclear", "not_on_page"))
    readings, missing = {}, []
    for name in fields:
        key = prompts.P1_KEYS[name]
        cell = values.get(key)
        if not isinstance(cell, parse.Scalar) and key in not_there:
            readings[name] = Reading("p1", State.ABSENT)
            continue
        if not isinstance(cell, parse.Scalar):
            missing.append(key)
            readings[name] = Reading("p1", State.UNREADABLE)
            continue
        r = reading_of("p1", name, cell, answer)
        if key in unclear:
            r = Reading("p1", State.UNREADABLE, r.raw, None, r.confidence)
        readings[name] = r
    if missing:
        errors.append(f"p1: no usable answer for {', '.join(missing)}")
    return readings


_NOT_AN_ITEM = re.compile(
    r"\W*((sub|grand|net|bill|invoice|gross|output|input|add|less|total)\b\W*)*"
    r"(total|taxable (value|amount)|[csi]gst|utgst|gst|cess|round(ed|ing)?\W*off|amount chargeable)\b"
    r"([\W\d]*(amount|value|qty|quantity|payable|tax(es)?|before|after|rs|inr|rupees|collected|on|at|of|invoice|bill|"
    r"carried|brought|forward|over)\b)*[\W\d]*", re.I)


def read_lines(answer: Response, pass_id: str, errors: list[str]) -> LinesReading:
    cut_off = answer.finish_reason == "length"
    rows = [{prompts.LINE_COLUMNS[c]: cell for c, cell in row.items()}
            for row in parse.read_table(answer.text, tuple(prompts.LINE_COLUMNS), cut_off)]
    if not rows:
        rows = [{k: c for k, c in row.items() if isinstance(c, parse.Scalar)} for row in parse.read_rows(answer.text)]
    if not rows:
        errors.append(f"{pass_id}.lines: no item rows in the answer")
    items, confidence = [], []
    for cells in rows:
        raw = {k: parse.doubt(c.text)[0] if c.text else None for k, c in cells.items()}
        if not is_item(raw) or (cut_off and items and raw == items[-1].raw):
            continue
        items.append(line_item(raw))
        confidence += [answer.span_confidence(c.start, c.end) for c in cells.values() if c.text]
    known = [c for c in confidence if c is not None]
    return LinesReading(pass_id, items, min(known) if known else None)


_TIMES = re.compile(r"[xX×*@]")


def is_item(raw: dict[str, str | None]) -> bool:
    """Many bills print the total and the taxes as rows of the item table, some with a
    quantity ("Total 245 PCS") or a rate ("CGST 9 %"). They carry no HSN code."""
    if raw.get("hsn"):
        return True
    if _NOT_AN_ITEM.fullmatch(raw.get("description") or ""):
        return False
    return any(raw.get(k) for k in ("description", "quantity", "rate"))     # an amount alone is a total without its label


def line_item(raw: dict[str, str | None]) -> LineItem:
    # A unit is never a number: a bill with no unit column can come back shifted one cell
    # to the left. "3 Mtr x 62.00" can come with the sign in a cell of its own.
    if re.fullmatch(r"[\d,]+(\.\d+)?", raw.get("unit") or ""):
        raw = raw | {"unit": None, "rate": raw["unit"], "taxable_amount": raw.get("taxable_amount") or raw.get("rate")}
    if _TIMES.fullmatch(raw.get("rate") or ""):
        raw = raw | {"rate": raw.get("taxable_amount"), "taxable_amount": None}
    if not raw.get("unit") or _TIMES.fullmatch(raw["unit"]):
        printed = re.search(r"\d\s*([A-Za-z]{2,})\.?$", raw.get("quantity") or "")
        raw = raw | {"unit": printed[1] if printed else None}
    if LINE_FIELDS["gst_rate"](raw.get("gst_rate")) is None and total_rate(raw):
        raw = raw | {"gst_rate": total_rate(raw)}     # worked out from the parts, so that raw and value never disagree
    values = {k: normalise(raw.get(k)) for k, normalise in LINE_FIELDS.items()}
    return LineItem(**values, raw=raw)


def total_rate(raw: dict[str, str | None]) -> str | None:
    """CGST and SGST percentages printed separately add up to the GST rate; IGST stands alone."""
    rate = LINE_FIELDS["gst_rate"]
    central, state, integrated = (rate(raw.get(k)) for k in ("cgst_rate", "sgst_rate", "igst_rate"))
    if central and state:
        return rate(str(Decimal(central) + Decimal(state)))
    return integrated
