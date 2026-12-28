"""One bill's result plus the reviewer's decisions: what it says now, and what is
still waiting for a person. The review screen, the export, the duplicate check
and the command line all read a bill through ``effective``.

Decision targets: ``field:<name>``, ``problem:<reason>``, ``lines``, ``bill``
(the all-clear for a bill with nothing specific flagged) and ``out`` (left out).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from bahi import normalise as N
from bahi.schemas import FIELDS, LINE_FIELDS, BillResult, LineItem, Reason, State, Status
from bahi.verify.policy import load_policy
from bahi.verify.rules import Issue, RulesConfig, check

# Reasons that are about the bill itself, not about how well we read it, with the
# fields each one is about when the result does not say.
PROBLEMS: dict[Reason, tuple[str, ...]] = {
    Reason.NOT_AN_INVOICE: ("doc_type",),
    Reason.INJECTION_SUSPECTED: (),
    Reason.TOTAL_MISMATCH: ("invoice_total",),
    Reason.WRONG_TAX_TYPE: ("cgst", "sgst", "igst"),
    Reason.TAX_SPLIT: ("cgst", "sgst"),
    Reason.LINES_MISMATCH: ("taxable_value",),
    Reason.WORDS_MISMATCH: ("amount_in_words",),
    Reason.GSTIN_FORMAT: ("supplier_gstin",),
    Reason.GSTIN_CHECK_DIGIT: ("supplier_gstin",),
    Reason.SUPPLIER_GSTIN_MISSING: ("supplier_gstin",),
    Reason.DATE_RANGE: ("invoice_date",),
    Reason.FIELD_BLANK: (),
}
# Worth saying, but verify does not hold a bill back for it, so neither does the app.
SOFT = {Reason.RATE_UNUSUAL}
TOLERANCE_PAISE = 100    # as in bahi.verify: bills round to the rupee
_AMOUNTS = ("taxable_value", "cgst", "sgst", "igst")
# What each problem is worked out from, beyond its own fields. Changing one of
# these after "use as printed" asks the question again.
_INPUTS = {
    Reason.TOTAL_MISMATCH: {*_AMOUNTS, "round_off", "invoice_total", "lines"},
    Reason.WORDS_MISMATCH: {"invoice_total", "amount_in_words"},
    Reason.WRONG_TAX_TYPE: {"supplier_gstin", "place_of_supply", "cgst", "sgst", "igst"},
    Reason.LINES_MISMATCH: {"taxable_value", "lines"},
}
DOC_TYPE_LABELS = {"tax_invoice": "Tax invoice", "bill_of_supply": "Bill of supply", "other": "Not an invoice"}


def indian(paise: int) -> str:
    """12345650 -> '1,23,456.50'."""
    rupees, rest = divmod(abs(paise), 100)
    digits = str(rupees)
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ("-" if paise < 0 else "") + ",".join(groups + [tail]) + f".{rest:02d}"


def plain(paise: int) -> str:
    rupees, rest = divmod(abs(paise), 100)
    return f"{'-' if paise < 0 else ''}{rupees}.{rest:02d}"


def shown(name: str, value, raw: str | None) -> str:
    """The text a person reads. ``value`` is a comparison key, so names and
    numbers are shown as printed."""
    kind = FIELDS[name].kind
    if value is None:
        return raw or ""
    if name in ("supplier_gstin", "buyer_gstin"):
        return value    # as mended by the checks (0 for O, 5 for S); the raw text still has the misread character
    if kind == "amount":
        return indian(value)
    if kind == "date":
        y, m, d = value.split("-")
        return f"{d}/{m}/{y}"
    if kind == "state":
        return f"{value} {N.STATE_CODES.get(value, '').title()}".strip()
    if kind == "class":
        return DOC_TYPE_LABELS.get(value, value)
    return raw or str(value)


@dataclass
class Effective:
    values: dict            # field -> canonical value or None
    texts: dict             # field -> text as shown
    lines: list[LineItem]
    flagged: list[str]      # fields that the reading leaves to a person
    open_fields: list[str]
    open_problems: list[Reason]
    problems: list[Reason]
    lines_open: bool
    bill_open: bool
    left_out: bool
    reviewers: list[str]

    @property
    def outstanding(self) -> int:
        if self.left_out:
            return 0
        return len(self.open_fields) + len(self.open_problems) + self.lines_open + self.bill_open

    @property
    def status(self) -> str:
        if self.left_out:
            return "left out"
        if self.outstanding:
            return "not reviewed"
        return "reviewed" if self.reviewers else "accepted"


def arithmetic(values: dict) -> tuple[list[int], int] | None:
    """(parts, printed total) when taxable + tax + round-off is not the total."""
    total = values.get("invoice_total")
    if total is None or values.get("taxable_value") is None:
        return None
    parts = [values[n] for n in _AMOUNTS if values.get(n) is not None]
    round_off = values.get("round_off")
    if abs(sum(parts) + (round_off or 0) - total) <= TOLERANCE_PAISE:
        return None
    return parts + ([round_off] if round_off else []), total


def unfound_amounts(result: BillResult) -> list[str]:
    """Blank amounts that the reading accepted on a bill without a total. Every bill has a total, so the reads
    more likely missed the part of the page that holds it. This guard is only in the app, not in the evaluation:
    see "After the test run" in docs/protocol.md."""
    total = result.fields.get("invoice_total")
    if total is None or total.status != Status.ACCEPT or total.value is not None:
        return []
    return [n for n, f in result.fields.items()
            if n in (*_AMOUNTS, "round_off", "invoice_total", "amount_in_words") and f.value is None]


def problem_fields(result: BillResult, reason: Reason) -> list[str]:
    named = [n for n, f in result.fields.items() if reason in f.reasons]
    return named or [n for n in PROBLEMS[reason] if n in result.fields]


def _recheck(result: BillResult, values: dict, decided: set[str], lines: list[LineItem]) -> list[Issue]:
    """Run the bill rules again on the values as the reviewer has them."""
    states = {}
    for name, field in result.fields.items():
        unknown = field.status == Status.ABSTAIN and name not in decided
        states[name] = State.PRESENT if values[name] is not None else State.UNREADABLE if unknown else State.ABSENT
    overrides = load_policy().get("rules", {})
    config = RulesConfig(**{k: tuple(v) if isinstance(v, list) else v for k, v in overrides.items()})
    return check(values, states, lines, date.today(), config)


def _problems(result: BillResult, issues: list[Issue], edited: set[str]) -> list[Reason]:
    """The problems the reading found, and any that the reviewer's changes created."""
    found = set(result.bill_reasons) | set(result.lines_reasons)
    for field in result.fields.values():
        found |= set(field.reasons)
    for issue in issues:
        # Only where a change is involved: the rest was judged when the bill was read.
        if edited & ({*issue.fields, "doc_type", "lines"}):
            found.add(issue.reason)
    return [r for r in PROBLEMS if r in found]


def _line_items(result: BillResult, decision: dict | None) -> list[LineItem]:
    if not decision or decision["action"] != "set":
        return result.lines
    return [LineItem(**{k: LINE_FIELDS[k](row.get(k)) for k in LINE_FIELDS}, raw=row) for row in decision["value"]]


def _line_values(item: LineItem) -> list:
    return [getattr(item, k) for k in LINE_FIELDS]


def effective(result: BillResult, decisions: dict[str, dict]) -> Effective:
    """``decisions`` is in the order the decisions were last made."""
    values, texts, decided, edited = {}, {}, set(), set()
    changed: dict[str, int] = {}    # field or "lines" whose value differs from the reading -> when
    order = list(decisions)
    for name, field in result.fields.items():
        value, raw = field.value, field.raw
        d = decisions.get(f"field:{name}")
        if d:
            decided.add(name)
            if d["action"] in ("set", "absent"):
                edited.add(name)
                value = FIELDS[name].normalise(d["value"]) if d["action"] == "set" else None
                raw = d.get("value")
                if value != field.value:
                    changed[name] = order.index(f"field:{name}")
        values[name] = value
        texts[name] = shown(name, value, raw)

    lines = _line_items(result, decisions.get("lines"))
    if decisions.get("lines", {}).get("action") == "set":
        edited.add("lines")
        if [_line_values(i) for i in lines] != [_line_values(i) for i in result.lines]:
            changed["lines"] = order.index("lines")
    issues = _recheck(result, values, decided, lines) if edited else []
    still_wrong = {i.reason for i in issues}
    problems = _problems(result, issues, edited)
    open_problems, settled = [], set()
    for reason in problems:
        fields = problem_fields(result, reason)
        d = decisions.get(f"problem:{reason}")
        inputs = set(fields) | _INPUTS.get(reason, set())
        if d and d["action"] == "as_printed":
            made = order.index(f"problem:{reason}")
            if not any(changed[n] > made for n in inputs & set(changed)):
                # Settles the fields too, but not one that we also read two ways.
                settled |= {n for n in fields if set(result.fields[n].reasons) <= set(PROBLEMS) | SOFT
                            and result.fields[n].status != Status.ABSTAIN}
                continue
        # A correction closes a problem only if it touches what the problem is about
        # and the rules no longer find it. They cannot see text that gives
        # instructions, so that one needs an explicit decision.
        if reason == Reason.INJECTION_SUSPECTED or not inputs & set(changed) or reason in still_wrong:
            open_problems.append(reason)

    unfound = unfound_amounts(result)
    flagged = [n for n, f in result.fields.items() if f.status != Status.ACCEPT or n in unfound]
    lines_flagged = result.lines_status != Status.ACCEPT
    nothing_specific = not (flagged or lines_flagged or problems)
    events = [e for e in decisions.values() if e["action"] != "undo"]
    return Effective(
        values=values,
        texts=texts,
        lines=lines,
        flagged=flagged,
        open_fields=[n for n in flagged if n not in decided and n not in settled],
        open_problems=open_problems,
        problems=problems,
        lines_open=lines_flagged and "lines" not in decisions,
        bill_open=result.bill_status != Status.ACCEPT and nothing_specific and "bill" not in decisions,
        left_out="out" in decisions,
        reviewers=sorted({e["by"] for e in events}),
    )


# --- Plain words ---------------------------------------------------------------

_SENTENCES = {
    Reason.LINES_MISMATCH: "The line amounts do not add up to the taxable value.",
    Reason.WORDS_MISMATCH: "The amount in words does not match the total.",
    Reason.GSTIN_FORMAT: "A GSTIN does not have the shape of a GSTIN.",
    Reason.GSTIN_CHECK_DIGIT: "A GSTIN fails its check digit, so at least one character is wrong.",
    Reason.SUPPLIER_GSTIN_MISSING: "No supplier GSTIN. Input tax credit cannot be claimed without one.",
    Reason.WRONG_TAX_TYPE: "Wrong tax type: within one state the tax is CGST and SGST, between states it is IGST.",
    Reason.TAX_SPLIT: "CGST and SGST are not equal.",
    Reason.DATE_RANGE: "The invoice date is in the future or very old.",
    Reason.NOT_AN_INVOICE: "This does not look like a tax invoice or a bill of supply.",
    Reason.INJECTION_SUSPECTED: "Text on the page tries to give instructions to the software. It was not followed. "
                                "Check this bill against the page.",
    Reason.FIELD_BLANK: "A field that must be filled in is blank on the bill.",
    Reason.RATE_UNUSUAL: "A tax rate on this bill is not one of the usual GST rates.",
    Reason.PASSES_DISAGREE: "Two readings differ.",
    Reason.MODEL_ABSTAINED: "The model could not read this.",
    Reason.LOW_CONFIDENCE: "The model was not sure of this reading.",
    Reason.SINGLE_READ: "Read only once, so there is nothing to compare it with.",
    Reason.PARSE_FAILED: "The reading could not be understood.",
}


def sentence(reason: Reason, name: str | None, values: dict, readings: dict) -> str:
    """``readings``: field -> [[pass id, state, printed text], ...]."""
    if reason == Reason.TOTAL_MISMATCH and (sums := arithmetic(values)):
        parts, total = sums
        added = " + ".join(map(indian, parts)).replace("+ -", "- ")
        return f"The total does not add up: {added} is not {indian(total)}."
    if reason == Reason.TOTAL_MISMATCH:
        return "The tax on the line items does not match the tax on the bill."
    if reason == Reason.PASSES_DISAGREE and name:
        seen = list(dict.fromkeys(raw if raw else "nothing" for _, _, raw in readings.get(name, [])))
        if len(seen) > 1:
            count = {2: "Two", 3: "Three"}.get(len(seen), str(len(seen)))
            return f"{count} readings differ: {', '.join(seen[:-1])} and {seen[-1]}."
    return _SENTENCES[reason]
