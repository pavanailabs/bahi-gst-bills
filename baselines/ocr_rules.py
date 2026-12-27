"""Baseline with no vision model: Tesseract (English), then rules over the word boxes."""

from __future__ import annotations

from pathlib import Path

from bahi.client import RAW_DIR
from bahi.schemas import FIELD_NAMES, FIELDS, CallInfo, Extraction, LinesReading, Reading, State

from . import tesseract_ocr as T
from .header_rules import Found, find_header
from .layout import rows_of
from .line_rules import find_lines

PASS_ID = "p1"


def _reading(name: str, hit: Found | None) -> Reading:
    if hit is None:
        return Reading(PASS_ID, State.ABSENT)
    value = FIELDS[name].normalise(hit.raw)
    state = State.PRESENT if value is not None else State.UNREADABLE
    return Reading(PASS_ID, state, hit.raw, value, round(hit.confidence, 3))


def from_words(words: list[T.Word], doc_id: str, corpus: str, model_id: str,
               fields=FIELD_NAMES, lines: bool = True, sparse: list[T.Word] | None = None) -> Extraction:
    """``sparse`` is a second OCR of the same pages, consulted only for fields the first did not give."""
    rows = rows_of(words)
    header = find_header(rows)
    if sparse:
        second = find_header(rows_of(sparse))
        header = {name: hit or second[name] for name, hit in header.items()}
    extraction = Extraction(doc_id, corpus, model_id, {n: [_reading(n, header[n])] for n in fields})
    if lines:
        items, confidence = find_lines(rows)
        extraction.lines = [LinesReading(PASS_ID, items, confidence)]
    return extraction


def extract_ocr(images: list[bytes], doc_id: str, corpus: str, fields=FIELD_NAMES, lines: bool = True,
                replay: bool = False, root: Path | str = RAW_DIR) -> Extraction:
    """With replay=True the images are ignored and the stored OCR is used."""
    model_id, record, cached = T.read_document(images, doc_id, corpus, replay=replay, root=root)
    extraction = from_words(T.words_of(record), doc_id, corpus, model_id, fields, lines, T.words_of(record, "sparse"))
    extraction.calls = [CallInfo(PASS_ID, record["seconds"], 0, 0, "stop", cached)]
    return extraction
