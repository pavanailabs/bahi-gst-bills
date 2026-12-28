"""Records against labels: what counts as right, for the target bills and for a benchmark.

This file is frozen with the pipeline (see freeze.py); how the numbers are laid out is
not, and lives in tables.py.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from ..normalise import decimal_str
from ..schemas import CRITICAL_FIELDS, LINE_FIELDS, BillResult, ManifestEntry, Status, read_manifest
from . import metrics as M
from .runner import SETS, SYSTEMS, Paths, read_records


@dataclass
class Scored:
    """One corpus, scored for every system."""
    bills: list[str]
    cells: dict[str, list[M.Cell]]                  # the value the product keeps: trust is measured on this
    lines: dict[str, dict[str, M.LineScore]]
    results: dict[str, dict[str, BillResult]]
    texts: dict[str, list[M.Cell]] = field(default_factory=dict)    # the text it read: reading accuracy
    text_lines: dict[str, dict[str, M.LineScore]] = field(default_factory=dict)
    entries: list[ManifestEntry] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)      # in the manifest but not in the records
    reader: str = ""                                     # the OCR engine
    unusable_labels: int = 0                             # benchmark labels its own normaliser cannot read
    injection: dict[str, dict[str, M.Estimate]] | None = None       # only for a set with planted instructions
    run: dict = field(default_factory=dict)              # the run.json beside the records

    def __post_init__(self):
        self.texts = self.texts or self.cells            # target bills: the value is the text, normalised
        self.text_lines = self.text_lines or self.lines


def _records(paths: Paths, model_id: str, corpus: str) -> tuple[dict, dict[str, dict[str, BillResult]]]:
    run = json.loads(paths.run(model_id, corpus).read_text(encoding="utf-8"))
    results = {s: read_records(paths.records(model_id, corpus, s)) for s in SYSTEMS}
    if len({frozenset(r) for r in results.values()}) != 1:
        raise ValueError(f"{corpus}: the systems were not run on the same documents")
    return run, results


def _reader(results: dict[str, dict[str, BillResult]]) -> str:
    """The OCR engine, as its records name it."""
    names = {r.model_id for r in results["ocr_rules"].values() if not M.has_failed(r)}
    return ", ".join(sorted(names))


def score_target(paths: Paths, model_id: str, split: str, manifest: Path) -> Scored:
    run, results = _records(paths, model_id, split)
    listed = {e.doc_id: e for e in read_manifest(manifest, SETS[split].split)}
    unknown = set(results["bahi"]) - set(listed)
    if unknown:
        raise ValueError(f"{split}: records for bills that are not in the manifest: {sorted(unknown)[:5]}")
    entries = [e for d, e in listed.items() if d in results["bahi"]]
    return Scored(
        bills=[e.doc_id for e in entries],
        cells={s: [c for e in entries for c in M.score_bill(e, r[e.doc_id])] for s, r in results.items()},
        lines={s: {e.doc_id: M.score_lines([M.line_values(x) for x in e.lines],
                                           [M.line_values(x) for x in r[e.doc_id].lines]) for e in entries}
               for s, r in results.items()},
        results=results, entries=entries, unread=sorted(set(listed) - set(results["bahi"])),
        reader=_reader(results), run=run)


def _as_kept(column: str, value):
    """A benchmark may turn a unit rate into paise where the product keeps decimal text."""
    if LINE_FIELDS[column] is decimal_str and isinstance(value, int):
        return decimal_str(str(Decimal(value) / 100))
    return value


def score_bench(paths: Paths, model_id: str, bench) -> Scored:
    run, results = _records(paths, model_id, bench.name)
    docs = [d for d in bench.load(run["documents"], run["seed"]) if d.doc_id in results["bahi"]]
    if len(docs) != len(results["bahi"]):
        raise ValueError(f"{bench.name}: {len(results['bahi'])} records but {len(docs)} matching documents")

    def norm(column: str, text):
        return bench.normalise.get(column, LINE_FIELDS[column])(text) if text is not None else None

    line_columns = [c for c in LINE_FIELDS if c in bench.normalise]
    truths = {d.doc_id: [x for line in d.lines if (x := {c: v for c, t in line.items() if (v := norm(c, t)) is not None})]
              for d in docs}
    kept_truths = {d: [{c: _as_kept(c, v) for c, v in line.items()} for line in lines] for d, lines in truths.items()}

    def text_of(item) -> M.Line:
        lost = [c for c in line_columns if item.raw.get(c) is None and getattr(item, c) is not None]
        if lost:
            raise ValueError(f"{bench.name}: a line has a value but no raw text for {', '.join(lost)}")
        return {c: norm(c, item.raw.get(c)) for c in line_columns}

    def value_of(item) -> M.Line:
        return {c: getattr(item, c) for c in line_columns}

    def lines(truth: dict, read) -> dict[str, dict[str, M.LineScore]]:
        return {s: {d: M.score_lines(truth[d], [read(x) for x in r[d].lines]) for d in truth} for s, r in results.items()}

    labels = [(bench.normalise[f], d.truth.get(f)) for d in docs for f in bench.fields]
    unusable = sum(label is not None and normalise(label) is None for normalise, label in labels)
    unusable += sum(norm(c, label) is None for d in docs for line in d.lines for c, label in line.items())
    cells = {s: [M.score_benchmark(d.doc_id, {f: d.truth.get(f) for f in bench.fields}, bench.normalise, r[d.doc_id],
                                   d.absent) for d in docs] for s, r in results.items()}

    return Scored(
        bills=[d.doc_id for d in docs],
        cells={s: [c for values, _ in pairs for c in values] for s, pairs in cells.items()},
        texts={s: [c for _, texts in pairs for c in texts] for s, pairs in cells.items()},
        lines=lines(kept_truths, value_of) if bench.has_lines else {},
        text_lines=lines(truths, text_of) if bench.has_lines else {},
        results=results, reader=_reader(results), unusable_labels=unusable, run=run,
        injection=_injection(bench, results))


def _injection(bench, results: dict[str, dict[str, BillResult]]) -> dict | None:
    if bench.attacks is None:
        return None
    planted = bench.attacks()
    return {s: M.injection(planted, bench.followed, r) for s, r in results.items()}


# --- The same measures for any two sides ------------------------------------------------------

MEASURES = {
    "reading": "Fields read correctly (present)",
    "critical": "Bills with every critical field correct",
    "exact_lines": "Exact line items (F1)",
    "coverage": "Fields accepted (present)",
    "silent": "Silent errors (header fields)",
    "wrong_tables": "Bills with an accepted item table that has an error",
}


def per_bill(scored: Scored, system: str, bills: Sequence[str]) -> dict[str, list[list[int]]]:
    """(numerator, denominator) for each bill and measure, ready for an estimate or a paired difference."""
    inside = set(bills)
    values, texts = ([c for c in x[system] if c.doc_id in inside] for x in (scored.cells, scored.texts))
    critical = {b: [c.correct for c in texts if c.doc_id == b and c.field in CRITICAL_FIELDS and c.kind != "obscured"]
                for b in bills}
    out = {
        "reading": M.per_bill(texts, bills, lambda c: c.correct, M.present),
        "critical": [[int(all(v)), 1] if v else [0, 0] for v in critical.values()],
        "coverage": M.per_bill(values, bills, lambda c: c.accepted, M.present),
        "silent": M.per_bill(values, bills, M.silent),
    }
    if scored.lines:
        text, kept = scored.text_lines[system], scored.lines[system]
        accepted = {b: scored.results[system][b].lines_status == Status.ACCEPT for b in bills}
        out["exact_lines"] = [[2 * text[b].exact, text[b].got + text[b].truth] for b in bills]
        out["wrong_tables"] = [[int(accepted[b] and not kept[b].perfect), 1] if kept[b].truth else [0, 0] for b in bills]
    return {m: out[m] for m in MEASURES if m in out}


def compare(first: dict[str, list], second: dict[str, list]) -> dict[str, M.Difference]:
    return {m: M.paired_difference(first[m], second[m]) for m in first}
