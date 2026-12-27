"""Shared contracts. Change these only through the lead (see CLAUDE.md).

Truth is always *what is printed on the page*, not what should have been printed.
A bill whose total is wrong has the wrong total as its truth, and is expected to
be flagged by the checks.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from pathlib import Path

from . import normalise as N

# --- Fields -----------------------------------------------------------------


@dataclass(frozen=True)
class FieldSpec:
    name: str
    label: str                       # wording for prompts and the review screen
    normalise: Callable              # printed text -> canonical value or None
    kind: str                        # text | id | date | amount | state | words | class
    critical: bool = False           # an error here blocks credit or misstates the books


HEADER_FIELDS: tuple[FieldSpec, ...] = (
    FieldSpec("doc_type", "Document type", N.doc_type, "class"),
    FieldSpec("supplier_name", "Supplier name", N.name, "text"),
    FieldSpec("supplier_gstin", "Supplier GSTIN", N.gstin, "id", critical=True),
    FieldSpec("invoice_number", "Invoice number", N.invoice_number, "id", critical=True),
    FieldSpec("invoice_date", "Invoice date", N.iso_date, "date", critical=True),
    FieldSpec("buyer_name", "Buyer name", N.name, "text"),
    FieldSpec("buyer_gstin", "Buyer GSTIN", N.gstin, "id", critical=True),
    FieldSpec("place_of_supply", "Place of supply", N.state_code, "state"),
    FieldSpec("taxable_value", "Total taxable value", N.amount_paise, "amount", critical=True),
    FieldSpec("cgst", "CGST amount", N.amount_paise, "amount", critical=True),
    FieldSpec("sgst", "SGST amount", N.amount_paise, "amount", critical=True),
    FieldSpec("igst", "IGST amount", N.amount_paise, "amount", critical=True),
    FieldSpec("round_off", "Round-off", N.amount_paise, "amount"),
    FieldSpec("invoice_total", "Invoice total", N.amount_paise, "amount", critical=True),
    FieldSpec("amount_in_words", "Amount in words", N.words_paise, "words"),
)
FIELDS: dict[str, FieldSpec] = {f.name: f for f in HEADER_FIELDS}
FIELD_NAMES: tuple[str, ...] = tuple(FIELDS)
CRITICAL_FIELDS: tuple[str, ...] = tuple(f.name for f in HEADER_FIELDS if f.critical)

LINE_FIELDS: dict[str, Callable] = {
    "description": N.name,
    "hsn": N.hsn,
    "quantity": N.decimal_str,
    "unit": N.unit,
    "rate": N.decimal_str,
    "taxable_amount": N.amount_paise,
    "gst_rate": N.decimal_str,       # total GST percent on the line (CGST + SGST, or IGST)
}


class State(StrEnum):
    PRESENT = "present"        # a value is printed and was read
    ABSENT = "absent"          # the page does not carry this field (IGST on a local bill)
    UNREADABLE = "unreadable"  # something is printed there but cannot be read


class Status(StrEnum):
    ACCEPT = "accept"    # use without a person looking; value None means "confirmed not on the page"
    REVIEW = "review"    # a value is proposed, a person must check it
    ABSTAIN = "abstain"  # no value is proposed, a person must type it


class Reason(StrEnum):
    # Problems with the document itself
    TOTAL_MISMATCH = "total_mismatch"              # taxable + tax + round-off != total
    LINES_MISMATCH = "lines_mismatch"              # line amounts do not sum to the taxable value
    WORDS_MISMATCH = "words_mismatch"              # amount in words != total
    GSTIN_FORMAT = "gstin_format"
    GSTIN_CHECK_DIGIT = "gstin_check_digit"
    SUPPLIER_GSTIN_MISSING = "supplier_gstin_missing"
    WRONG_TAX_TYPE = "wrong_tax_type"              # IGST on an intra-state supply, or the reverse
    TAX_SPLIT = "tax_split"                        # CGST != SGST
    DATE_RANGE = "date_range"                      # in the future, or implausibly old
    NOT_AN_INVOICE = "not_an_invoice"
    INJECTION_SUSPECTED = "injection_suspected"    # page text that addresses the reader or the software
    FIELD_BLANK = "field_blank"                    # a mandatory field is not filled in
    RATE_UNUSUAL = "rate_unusual"                  # soft: tax rate is not a known slab
    # Problems with our reading
    PASSES_DISAGREE = "passes_disagree"
    MODEL_ABSTAINED = "model_abstained"
    LOW_CONFIDENCE = "low_confidence"
    SINGLE_READ = "single_read"                    # no second read to compare with
    PARSE_FAILED = "parse_failed"                  # model output or value could not be parsed


# --- What extraction produces ------------------------------------------------


@dataclass
class Reading:
    """One pass's answer for one field."""
    pass_id: str
    state: State
    raw: str | None = None
    value: str | int | None = None       # raw after FieldSpec.normalise; None if it did not parse
    confidence: float | None = None      # lowest token probability over the value; None if unavailable


@dataclass
class LineItem:
    """Canonical values (see LINE_FIELDS); raw text is kept beside them."""
    description: str | None = None
    hsn: str | None = None
    quantity: str | None = None
    unit: str | None = None
    rate: str | None = None
    taxable_amount: int | None = None
    gst_rate: str | None = None
    raw: dict[str, str | None] = field(default_factory=dict)


@dataclass
class LinesReading:
    pass_id: str
    items: list[LineItem]
    confidence: float | None = None


@dataclass
class CallInfo:
    pass_id: str
    latency_s: float
    prompt_tokens: int
    completion_tokens: int
    finish_reason: str
    cached: bool


@dataclass
class Extraction:
    doc_id: str
    corpus: str
    model_id: str
    readings: dict[str, list[Reading]]               # every requested field has at least one reading
    lines: list[LinesReading] = field(default_factory=list)
    notices: list[Reason] = field(default_factory=list)   # page-level signals seen while reading
    errors: list[str] = field(default_factory=list)       # malformed output, truncation
    calls: list[CallInfo] = field(default_factory=list)


# --- What the decision layer produces: the result record ----------------------


@dataclass
class FieldResult:
    value: str | int | None
    status: Status
    reasons: list[Reason] = field(default_factory=list)
    trust: float = 0.0        # 0 to 1, higher is safer; orders fields for the risk-coverage curve
    raw: str | None = None


@dataclass
class BillResult:
    doc_id: str
    corpus: str
    system: str               # bahi | patram_single_pass | ocr_rules | ...
    model_id: str
    fields: dict[str, FieldResult]
    lines: list[LineItem] = field(default_factory=list)
    lines_status: Status = Status.REVIEW
    lines_reasons: list[Reason] = field(default_factory=list)
    bill_status: Status = Status.REVIEW     # accept only if every critical field and the lines are accepted and nothing is flagged
    bill_reasons: list[Reason] = field(default_factory=list)
    seconds: float = 0.0
    errors: list[str] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_json(cls, line: str) -> BillResult:
        d = json.loads(line)
        d["fields"] = {k: FieldResult(v["value"], Status(v["status"]), [Reason(r) for r in v["reasons"]],
                                      v["trust"], v.get("raw")) for k, v in d["fields"].items()}
        d["lines"] = [LineItem(**x) for x in d["lines"]]
        for k in ("lines_status", "bill_status"):
            d[k] = Status(d[k])
        for k in ("lines_reasons", "bill_reasons"):
            d[k] = [Reason(r) for r in d[k]]
        return cls(**d)


# --- Manifest: one line per bill ----------------------------------------------


@dataclass
class TruthField:
    value: str | int | None      # canonical, as printed; None when absent
    raw: str | None = None       # exact printed text
    legible: bool = True         # False when a stamp or damage hides it from a careful person


@dataclass
class ManifestEntry:
    doc_id: str
    split: str                   # dev | test
    layout: str
    degradation: str
    case_type: str               # clean, or the planted problem
    image_paths: list[str]       # relative to the manifest's folder
    truth: dict[str, TruthField]         # every name in FIELD_NAMES
    lines: list[LineItem]
    expected_reasons: list[Reason] = field(default_factory=list)  # any one of these on the bill counts as caught
    expected_flagged: list[str] = field(default_factory=list)     # fields that must not be auto-accepted
    held_out_layout: bool = False
    severity: str = "none"       # none | mild | hard: how badly the page is degraded
    seed: int = 0
    note: str = ""

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_json(cls, line: str) -> ManifestEntry:
        d = json.loads(line)
        d["truth"] = {k: TruthField(**v) for k, v in d["truth"].items()}
        d["lines"] = [LineItem(**x) for x in d["lines"]]
        d["expected_reasons"] = [Reason(r) for r in d["expected_reasons"]]
        return cls(**d)


def read_manifest(path: str | Path, split: str | None = None) -> Iterator[ManifestEntry]:
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                entry = ManifestEntry.from_json(line)
                if split is None or entry.split == split:
                    yield entry
