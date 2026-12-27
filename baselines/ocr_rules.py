"""Baseline with no vision model: Tesseract (English), then rules over the word boxes.

Each page is cleaned up in two ways and read once each. Where the two readings differ,
p1 holds the answer the baseline gives and p2 the other one, so that our checks can use
the agreement between them exactly as they do for Patram's passes.
"""

from __future__ import annotations

from pathlib import Path

from bahi import gstin
from bahi.client import RAW_DIR
from bahi.extract.instructions import addresses_software
from bahi.schemas import FIELD_NAMES, FIELDS, LINE_FIELDS, CallInfo, Extraction, LineItem, LinesReading, Reading, Reason, State

from . import tesseract_ocr as T
from .header_rules import Found, find_header
from .layout import Row, rows_of
from .line_rules import find_lines

PASSES = ("p1", "p2")


def _reading(pass_id: str, name: str, hit: Found | None) -> Reading:
    if hit is None:
        return Reading(pass_id, State.ABSENT)
    value = FIELDS[name].normalise(hit.raw)
    state = State.PRESENT if value is not None else State.UNREADABLE
    return Reading(pass_id, state, hit.raw, value, round(hit.confidence, 3))


def _worth(name: str, hit: Found | None) -> tuple:
    """What makes one of two different answers the better one. The page read more clearly comes first anyway."""
    value = FIELDS[name].normalise(hit.raw) if hit else None
    return value is not None, name.endswith("_gstin") and gstin.valid(value), hit is not None


def _table_worth(items: list[LineItem], taxable: int | None) -> tuple:
    """A table that adds up to the taxable value comes first, then the one with more cells read."""
    adds_up = bool(items) and sum(i.taxable_amount or 0 for i in items) == taxable
    return adds_up, sum(getattr(i, name) is not None for i in items for name in LINE_FIELDS)


def _header(rows: list[Row], sparse: list[T.Word] | None) -> dict[str, Found | None]:
    """``sparse`` is a second OCR of the same picture, consulted only for fields the first did not give."""
    header = find_header(rows)
    second = find_header(rows_of(sparse)) if sparse else {}
    return {name: hit or second.get(name) for name, hit in header.items()}


def clearness(words: list[T.Word]) -> float:
    return sum(w.conf for w in words if len(w.text) > 1 and w.conf > 0.5)


def from_words(readings: list[tuple[list[T.Word], list[T.Word] | None]], doc_id: str, corpus: str, model_id: str,
               fields=FIELD_NAMES, lines: bool = True) -> Extraction:
    """One (words, sparse words) for each time the pages were read."""
    readings = sorted(readings, key=lambda r: -clearness(r[0]))
    pages = [rows_of(words) for words, _ in readings]
    headers = [_header(rows, sparse) for rows, (_, sparse) in zip(pages, readings)]
    extraction = Extraction(doc_id, corpus, model_id, {})
    for name in fields:
        hits = sorted((h[name] for h in headers), key=lambda hit: _worth(name, hit), reverse=True)
        extraction.readings[name] = [_reading(p, name, hit) for p, hit in zip(PASSES, hits)]
    if any(addresses_software("\n".join(r.text for r in rows)) for rows in pages):   # Bahi's test, on all the text
        extraction.notices.append(Reason.INJECTION_SUSPECTED)
    if lines:
        taxable = extraction.readings["taxable_value"][0].value if "taxable_value" in fields else None
        tables = sorted((find_lines(rows) for rows in pages), key=lambda t: _table_worth(t[0], taxable), reverse=True)
        extraction.lines = [LinesReading(p, *table) for p, table in zip(PASSES, tables)]
    return extraction


def extract_ocr(images: list[bytes], doc_id: str, corpus: str, fields=FIELD_NAMES, lines: bool = True,
                replay: bool = False, root: Path | str = RAW_DIR) -> Extraction:
    """With replay=True the images are ignored and the stored OCR is used."""
    model_id, record, cached = T.read_document(images, doc_id, corpus, replay=replay, root=root)
    readings = [(T.words_of(record, f"{prefix}tsv"), T.words_of(record, f"{prefix}sparse")) for prefix in ("", "soft_")]
    extraction = from_words(readings, doc_id, corpus, model_id, fields, lines)
    extraction.calls = [CallInfo("p1", record["seconds"], 0, 0, "stop", cached)]
    return extraction
