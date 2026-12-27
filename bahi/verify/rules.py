"""Checks on what a bill says. Pure functions, no I/O.

``check`` finds problems; ``support`` finds identities that hold, which is
evidence that the amounts in them were read correctly. A rule whose inputs are
missing says nothing.

An input is *known* when it was read with a value, or (for a tax or the
round-off) confirmed absent, which counts as zero. Unreadable, unparsed and
not-requested fields are unknown.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .. import gstin
from ..normalise import STATE_CODES
from ..schemas import LineItem, Reason, State

CALL_FAILED = "call failed"      # ends the error that extraction records when a question got no answer
TAXES = ("cgst", "sgst", "igst")
UNREGISTERED = {"URP", "UNREGISTERED", "NA", "NIL"}
INVOICE_TYPES = ("tax_invoice", "bill_of_supply")
# Superseded and current codes for the same place.
SAME_STATE = {"28": "37", "25": "26"}


@dataclass(frozen=True)
class RulesConfig:
    """Override any of these under "rules" in policy.json."""

    # Flagging tolerance. Tax is rounded to the nearest rupee (CGST Act s.170) and
    # many bills round the total without printing a round-off line, so differences
    # under a rupee are normal.
    tolerance_paise: int = 100
    # An identity only counts as evidence when it is near exact, otherwise a
    # misread paise digit would earn support.
    support_tolerance_paise: int = 5
    max_age_days: int = 730

    # Total GST percent per line. A soft signal only.
    # From 22 September 2025 (56th GST Council, PIB, "effect from 22nd September 2025":
    # https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/sep/doc202594628401.pdf)
    # the schedules of Notification 9/2025-Central Tax (Rate) give CGST 2.5, 9, 20,
    # 1.5, 0.125, 0.75 and 14 percent; GST is twice that, plus 0 for exempt goods.
    # Schedule rates were read from a reproduction of the notification:
    # https://www.caclubindia.com/notice_circulars/notification-no-9-2025-central-tax-rate-dated-17th-september-2025-revised-gst-rates-on-intra-state-supply-of-goods-11493.asp
    slabs: tuple[str, ...] = ("0", "0.25", "1.5", "3", "5", "18", "28", "40")
    slabs_changed_on: str = "2025-09-22"
    old_slabs: tuple[str, ...] = ("0", "0.25", "1.5", "3", "5", "12", "18", "28")


@dataclass(frozen=True)
class Issue:
    reason: Reason
    fields: tuple[str, ...]      # fields a person has to look at; empty for a lines-only problem
    hard: bool = True


class _Bill:
    def __init__(self, values: dict, states: dict[str, State], lines: list[LineItem]):
        self.values, self.states, self.lines = values, states, lines

    def get(self, name: str):
        return self.values.get(name) if self.states.get(name) == State.PRESENT else None

    def absent(self, name: str) -> bool:
        return self.states.get(name) == State.ABSENT

    def amount(self, name: str) -> int | None:
        """A tax or the round-off: absent counts as zero."""
        return 0 if self.absent(name) else self.get(name)

    def taxes(self) -> int | None:
        amounts = [self.amount(n) for n in TAXES]
        return None if None in amounts else sum(amounts)

    def line_sum(self) -> int | None:
        amounts = [x.taxable_amount for x in self.lines]
        return sum(amounts) if amounts and None not in amounts else None

    def line_tax(self) -> Decimal | None:
        if not self.lines or any(x.taxable_amount is None or x.gst_rate is None for x in self.lines):
            return None
        return sum(Decimal(x.taxable_amount) * Decimal(x.gst_rate) / 100 for x in self.lines)

    def total_gap(self) -> int | None:
        """taxable + taxes + round-off - total."""
        parts = [self.get("taxable_value"), self.taxes(), self.amount("round_off")]
        total = self.get("invoice_total")
        return None if total is None or None in parts else sum(parts) - total

    def supply_gap(self) -> int | None:
        """A bill of supply often has no taxable value: its lines add up to the total."""
        if self.get("doc_type") != "bill_of_supply" or not self.absent("taxable_value"):
            return None
        total, lines, round_off = self.get("invoice_total"), self.line_sum(), self.amount("round_off")
        return None if None in (total, lines, round_off) else lines + round_off - total

    def state_of(self, name: str) -> str | None:
        value = self.get(name)
        if value is None or not gstin.well_formed(value) or value[:2] not in STATE_CODES:
            return None
        return value[:2]

    def place_of_supply(self) -> str | None:
        """The buyer's GSTIN state stands in only when no place of supply is printed."""
        if self.states.get("place_of_supply") in (None, State.ABSENT):
            return self.state_of("buyer_gstin")
        return self.get("place_of_supply")


# --- What an answer can mean in its field ------------------------------------------

_DIGIT = {"O": "0", "I": "1", "Z": "2", "S": "5", "G": "6", "B": "8"}
_LETTER = {digit: letter for letter, digit in _DIGIT.items()}
# Fifteen characters: 2 digits, 5 letters, 4 digits, a letter, either, Z, either.
_GSTIN_SLOTS = "ddLLLLLddddL?Z?"
MAX_ROUND_OFF_PAISE = 1000


def plausible(name: str, value):
    """The value as this field can hold it, or None if it cannot.

    A GSTIN fixes which characters are digits and which are letters, so an S read
    where only a digit can stand is a 5. The two open positions, the last of them the
    check character, are never touched, and the check digit is not consulted: a GSTIN
    printed with a wrong check digit stays wrong and is flagged. Rounding moves a total
    by a rupee or so, never by hundreds, and a tax is never negative: such an answer is
    some other amount."""
    if value is None:
        return None
    if name in ("supplier_gstin", "buyer_gstin") and len(value) == len(_GSTIN_SLOTS):
        swap = {"d": _DIGIT, "L": _LETTER, "Z": {"2": "Z"}, "?": {}}
        return "".join(swap[slot].get(c, c) for slot, c in zip(_GSTIN_SLOTS, value))
    if (name == "round_off" and abs(value) > MAX_ROUND_OFF_PAISE) or (name in TAXES and value < 0):
        return None
    return value


def spaceless(value):
    """Two readings of a name that differ only in spacing are the same reading: "S. K. Traders", "SK Traders"."""
    return value.replace(" ", "") if isinstance(value, str) else value


def check(values: dict, states: dict[str, State], lines: list[LineItem], as_of: date,
          config: RulesConfig = RulesConfig()) -> list[Issue]:
    bill = _Bill(values, states, lines)
    if bill.get("doc_type") == "other":
        return [Issue(Reason.NOT_AN_INVOICE, ("doc_type",))]
    return [*_gstins(bill), *_blank_fields(bill), *_tax_type(bill), *_tax_split(bill, config),
            *_amounts(bill, config), *_dates(bill, as_of, config), *_rates(bill, config)]


def _gstins(bill: _Bill):
    for name in ("supplier_gstin", "buyer_gstin"):
        value = bill.get(name)
        if value is None or value in UNREGISTERED:
            continue
        if not gstin.well_formed(value):
            yield Issue(Reason.GSTIN_FORMAT, (name,))
        elif not gstin.valid(value):
            yield Issue(Reason.GSTIN_CHECK_DIGIT, (name,))
    if bill.absent("supplier_gstin") or bill.get("supplier_gstin") in UNREGISTERED:
        yield Issue(Reason.SUPPLIER_GSTIN_MISSING, ("supplier_gstin",))


def _blank_fields(bill: _Bill):
    if bill.get("doc_type") in INVOICE_TYPES:
        for name in ("invoice_number", "invoice_date"):
            if bill.absent(name):
                yield Issue(Reason.FIELD_BLANK, (name,))


def _tax_type(bill: _Bill):
    """A flag, never a correction: SEZ and some other supplies break the usual rule."""
    supplier, place = bill.state_of("supplier_gstin"), bill.place_of_supply()
    if supplier is None or place is None:
        return
    intra = SAME_STATE.get(supplier, supplier) == SAME_STATE.get(place, place)
    wrong = (bill.get("igst"),) if intra else (bill.get("cgst"), bill.get("sgst"))
    if any(wrong):
        yield Issue(Reason.WRONG_TAX_TYPE, TAXES)


def _tax_split(bill: _Bill, config: RulesConfig):
    cgst, sgst = bill.amount("cgst"), bill.amount("sgst")
    if cgst is not None and sgst is not None and abs(cgst - sgst) > config.tolerance_paise:
        yield Issue(Reason.TAX_SPLIT, ("cgst", "sgst"))


def _amounts(bill: _Bill, config: RulesConfig):
    off = config.tolerance_paise
    total, words = bill.get("invoice_total"), bill.get("amount_in_words")
    taxable, line_sum = bill.get("taxable_value"), bill.line_sum()

    gap = bill.total_gap() if bill.total_gap() is not None else bill.supply_gap()
    if gap is not None and abs(gap) > off:
        yield Issue(Reason.TOTAL_MISMATCH, ("invoice_total",))
    if total is not None and words is not None and abs(total - words) > off:
        yield Issue(Reason.WORDS_MISMATCH, ("invoice_total", "amount_in_words"))
    if taxable is None or line_sum is None:
        return
    if abs(line_sum - taxable) > off:
        # No header field named: a dropped or misread row is the likelier cause.
        yield Issue(Reason.LINES_MISMATCH, ())
        return
    implied, charged = bill.line_tax(), bill.taxes()
    if (implied is not None and charged is not None and bill.get("doc_type") != "bill_of_supply"
            and abs(implied - charged) > off):
        yield Issue(Reason.TOTAL_MISMATCH, TAXES)


def _dates(bill: _Bill, as_of: date, config: RulesConfig):
    value = bill.get("invoice_date")
    if value is not None:
        age = (as_of - date.fromisoformat(value)).days
        if age < 0 or age > config.max_age_days:
            yield Issue(Reason.DATE_RANGE, ("invoice_date",))


def _rates(bill: _Bill, config: RulesConfig):
    day = bill.get("invoice_date")
    if day is None:
        slabs = config.slabs + config.old_slabs
    else:
        slabs = config.slabs if day >= config.slabs_changed_on else config.old_slabs
    known = {Decimal(s) for s in slabs}
    if any(x.gst_rate is not None and Decimal(x.gst_rate) not in known for x in bill.lines):
        yield Issue(Reason.RATE_UNUSUAL, TAXES, hard=False)


def rows_multiply(lines: list[LineItem], tolerance_paise: int = 100) -> bool:
    """Whether quantity times rate gives the amount on every row that has all three. A
    discount breaks it too, so a failure only asks for a second look at the table."""
    return all(abs(Decimal(x.quantity) * Decimal(x.rate) * 100 - x.taxable_amount) <= tolerance_paise
               for x in lines if None not in (x.quantity, x.rate, x.taxable_amount))


def rounding_unexplained(values: dict, states: dict[str, State]) -> bool:
    """The total is a few paise off and no round-off was found. Some bills round without
    saying so; on others the small line is there and every pass missed it."""
    bill = _Bill(values, states, [])
    gap = bill.total_gap()
    return bill.absent("round_off") and gap is not None and 0 < abs(gap) <= 100


def support(values: dict, states: dict[str, State], lines: list[LineItem],
            config: RulesConfig = RulesConfig()) -> dict[str, list[str]]:
    """Field name -> the checks it takes part in that hold."""
    bill = _Bill(values, states, lines)
    near = config.support_tolerance_paise
    found: dict[str, list[str]] = {}

    def holds(check_name: str, *fields: str) -> None:
        for field in fields:
            found.setdefault(field, []).append(check_name)

    for name in ("supplier_gstin", "buyer_gstin"):
        if gstin.valid(bill.get(name)):
            holds("gstin_check_digit", name)

    total, words = bill.get("invoice_total"), bill.get("amount_in_words")
    if total and words is not None and abs(total - words) <= near:
        holds("words_total", "invoice_total", "amount_in_words")

    gap = bill.total_gap()
    if gap is not None:
        terms = ("taxable_value", *TAXES, "round_off", "invoice_total")
        many = sum(bool(bill.amount(n)) for n in terms) >= 2
        if abs(gap) <= near and many:
            holds("total_equation", *terms)
        # A total rounded to the rupee with no round-off line speaks only for the
        # total: the gap could as well be a round-off line or paise that we misread.
        elif bill.absent("round_off") and total % 100 == 0 and abs(gap) <= 50 and many:
            holds("total_equation", "invoice_total")

    cgst, sgst = bill.get("cgst"), bill.get("sgst")
    if cgst and sgst and abs(cgst - sgst) <= near:
        holds("tax_split", "cgst", "sgst")

    line_sum, taxable = bill.line_sum(), bill.get("taxable_value")
    if taxable and line_sum is not None and abs(line_sum - taxable) <= near:
        holds("lines_sum", "taxable_value")
        implied, charged = bill.line_tax(), bill.taxes()
        if implied and charged and abs(implied - charged) <= near:
            holds("line_rates", *(n for n in TAXES if bill.get(n)))
    supply = bill.supply_gap()
    if supply is not None and abs(supply) <= near:
        holds("lines_sum", "invoice_total")

    place = bill.get("place_of_supply")
    if place is not None and place == bill.state_of("buyer_gstin"):
        holds("buyer_state", "place_of_supply")
    return found
