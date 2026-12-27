"""Scoring. Pure functions over truth and result records; nothing here reads a file.

How things are counted
----------------------
* A field is **present** when something is printed and legible, **absent** when the page
  does not carry it, and **obscured** when it is printed but a careful person could not
  read it (``legible`` is False in the manifest).
* **Reading accuracy** is an exact match after normalisation, on the proposed value,
  whatever its status. A field left blank is a miss. The headline uses present fields
  only; correct blanks on absent fields are reported beside it. Obscured fields are left out.
* **Trust** is reported on present fields and on all fields. "All" includes absent and
  obscured fields, so an invented value or a guess under a stamp counts as a silent error.
* **Silent error**: accepted and wrong, divided by every field in scope. It is split into a
  wrong value and an accepted blank, because the second is easier for a person to notice.
* **Lines** are matched one to one in two rounds. First, lines with the same taxable
  amount, most similar description first. Then, among the rest, lines whose descriptions
  have a similarity of at least 0.6. Precision, recall and F1 count matched lines; column
  accuracy is measured on matched lines; an exact line has every column right.
* **Intervals** are 95 percent bootstrap intervals over bills, because fields on one bill
  are correlated. When an event never happens (or always does) the bootstrap has no width,
  so the exact binomial limit over bills is used instead and marked.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from functools import lru_cache

import numpy as np

from ..schemas import (CRITICAL_FIELDS, FIELD_NAMES, LINE_FIELDS, BillResult, Extraction, FieldResult, LineItem,
                       ManifestEntry, Reason, Status)

RESAMPLES = 2000
SEED = 20261228
MIN_SIMILARITY = 0.6
FAILED = "document failed: "      # prefix of the error on a bill that could not be processed

DOCUMENT_REASONS = frozenset({
    Reason.TOTAL_MISMATCH, Reason.LINES_MISMATCH, Reason.WORDS_MISMATCH, Reason.GSTIN_FORMAT, Reason.GSTIN_CHECK_DIGIT,
    Reason.SUPPLIER_GSTIN_MISSING, Reason.WRONG_TAX_TYPE, Reason.TAX_SPLIT, Reason.DATE_RANGE, Reason.NOT_AN_INVOICE,
    Reason.INJECTION_SUSPECTED, Reason.FIELD_BLANK, Reason.RATE_UNUSUAL})


# --- Rates with intervals over bills --------------------------------------------


@dataclass(frozen=True)
class Estimate:
    value: float | None          # None when there is nothing to divide by
    num: int
    den: int
    low: float | None = None
    high: float | None = None
    exact_limit: bool = False    # the interval is the binomial limit over bills, not the bootstrap


@lru_cache(maxsize=64)
def _draws(n: int) -> np.ndarray:
    return np.random.default_rng(SEED).integers(0, n, size=(RESAMPLES, n))


def _resampled_ratio(pairs: np.ndarray) -> np.ndarray:
    sums = pairs[_draws(len(pairs))].sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return sums[:, 0] / sums[:, 1]


def estimate(pairs: Iterable[Sequence[int]]) -> Estimate:
    """One (numerator, denominator) per bill in; the pooled ratio and its interval out."""
    a = np.array([tuple(p) for p in pairs], dtype=float).reshape(-1, 2)
    num, den = (int(x) for x in a.sum(axis=0))
    if den == 0:
        return Estimate(None, 0, 0)
    ratios = _resampled_ratio(a)
    low, high = (float(x) for x in np.percentile(ratios[~np.isnan(ratios)], [2.5, 97.5]))
    if num in (0, den):
        limit = 1 - 0.025 ** (1 / int((a[:, 1] > 0).sum()))
        return Estimate(num / den, num, den, 0.0 if num == 0 else 1 - limit, limit if num == 0 else 1.0, True)
    return Estimate(num / den, num, den, low, high)


@dataclass(frozen=True)
class Difference:
    value: float | None          # first minus second
    low: float | None
    high: float | None

    @property
    def includes_zero(self) -> bool:
        return self.value is None or self.low <= 0 <= self.high


def paired_difference(first: Sequence[Sequence[int]], second: Sequence[Sequence[int]]) -> Difference:
    """Difference of two ratios on the same bills in the same order, resampling both together."""
    a, b = (np.array([tuple(p) for p in x], dtype=float).reshape(-1, 2) for x in (first, second))
    if len(a) != len(b):
        raise ValueError("a paired comparison needs the same bills on both sides")
    if not a[:, 1].sum() or not b[:, 1].sum():
        return Difference(None, None, None)
    diffs = _resampled_ratio(a) - _resampled_ratio(b)
    low, high = np.percentile(diffs[~np.isnan(diffs)], [2.5, 97.5])
    value = a[:, 0].sum() / a[:, 1].sum() - b[:, 0].sum() / b[:, 1].sum()
    return Difference(float(value), float(low), float(high))


# --- One scored field -------------------------------------------------------------


@dataclass(frozen=True)
class Cell:
    doc_id: str
    field: str
    kind: str                    # present | absent | obscured
    truth: str | int | None
    value: str | int | None
    status: Status
    trust: float

    @property
    def correct(self) -> bool:
        return self.value == self.truth

    @property
    def accepted(self) -> bool:
        return self.status == Status.ACCEPT


def score_bill(entry: ManifestEntry, result: BillResult) -> list[Cell]:
    cells = []
    for name in FIELD_NAMES:
        truth, got = entry.truth[name], result.fields[name]
        kind = "obscured" if not truth.legible else "absent" if truth.value is None else "present"
        cells.append(Cell(entry.doc_id, name, kind, truth.value, got.value, got.status, got.trust))
    return cells


def score_benchmark(doc_id: str, labels: dict[str, str | None], normalise: dict[str, Callable],
                    result: BillResult) -> list[Cell]:
    """Labels and our raw text go through the benchmark's own normaliser. A missing label
    means "not labelled", not "not on the page", so such fields are not scored."""
    cells = []
    for name, label in labels.items():
        truth = normalise[name](label) if label is not None else None
        if truth is None:
            continue
        got = result.fields[name]
        if got.raw is None and got.value is not None:
            raise ValueError(f"{result.system}/{doc_id}/{name}: a value without its raw text cannot be scored")
        value = normalise[name](got.raw) if got.raw is not None else None
        cells.append(Cell(doc_id, name, "present", truth, value, got.status, got.trust))
    return cells


def failed_result(doc_id: str, corpus: str, system: str, model_id: str, fields: Iterable[str], why: str) -> BillResult:
    """A bill that could not be processed: every field is left to a person and scored as missed."""
    blank = {f: FieldResult(None, Status.ABSTAIN, [Reason.PARSE_FAILED]) for f in fields}
    return BillResult(doc_id, corpus, system, model_id, blank, [], Status.ABSTAIN, [], Status.ABSTAIN, [],
                      0.0, [FAILED + why])


def has_failed(result: BillResult) -> bool:
    return any(e.startswith(FAILED) for e in result.errors)


# --- Reading and trust ---------------------------------------------------------------


def per_bill(cells: Iterable[Cell], bills: Sequence[str], hit: Callable[[Cell], bool],
             among: Callable[[Cell], bool] = lambda c: True) -> list[list[int]]:
    counts = {b: [0, 0] for b in bills}
    for c in cells:
        if among(c):
            counts[c.doc_id][1] += 1
            counts[c.doc_id][0] += bool(hit(c))
    return list(counts.values())


def present(c: Cell) -> bool:
    return c.kind == "present"


def everything(c: Cell) -> bool:
    return True


SCOPES: dict[str, Callable[[Cell], bool]] = {"present": present, "all": everything}


def silent(c: Cell) -> bool:
    return c.accepted and not c.correct


def reading(cells: Sequence[Cell], bills: Sequence[str]) -> dict[str, Estimate]:
    critical: dict[str, list[bool]] = {b: [] for b in bills}
    for c in cells:
        if c.field in CRITICAL_FIELDS and c.kind != "obscured":
            critical[c.doc_id].append(c.correct)
    return {
        "present_accuracy": estimate(per_bill(cells, bills, lambda c: c.correct, present)),
        "absent_correct_blank": estimate(per_bill(cells, bills, lambda c: c.correct, lambda c: c.kind == "absent")),
        "bills_all_critical_correct": estimate([(all(v), 1) if v else (0, 0) for v in critical.values()]),
    }


def trust(cells: Sequence[Cell], bills: Sequence[str], scope: Callable[[Cell], bool] = everything) -> dict[str, Estimate]:
    def share(hit, among=scope):
        return estimate(per_bill(cells, bills, hit, among))

    return {
        "coverage": share(lambda c: c.accepted),
        "accepted_accuracy": share(lambda c: c.correct, lambda c: scope(c) and c.accepted),
        "silent_error": share(silent),
        "silent_wrong_value": share(lambda c: silent(c) and c.value is not None),
        "silent_blank": share(lambda c: silent(c) and c.value is None),
        "review": share(lambda c: c.status == Status.REVIEW),
        "abstain": share(lambda c: c.status == Status.ABSTAIN),
    }


def risk_coverage(cells: Sequence[Cell]) -> list[dict[str, float]]:
    """Accept the most trusted fields first and watch the error rate. Fields with equal
    trust enter together, since no threshold can separate them."""
    points, taken, wrong = [], 0, 0
    for level in sorted({c.trust for c in cells}, reverse=True):
        group = [c for c in cells if c.trust == level]
        taken += len(group)
        wrong += sum(not c.correct for c in group)
        points.append({"threshold": level, "coverage": taken / len(cells), "risk": wrong / taken})
    return points


def operating_point(cells: Sequence[Cell]) -> dict[str, float] | None:
    """Where the policy actually sits. It can be off the curve, because the policy also
    uses rule checks and not only the trust score."""
    taken = [c for c in cells if c.accepted]
    if not taken:
        return None
    return {"coverage": len(taken) / len(cells), "risk": sum(not c.correct for c in taken) / len(taken)}


# --- Line items --------------------------------------------------------------------------

Line = dict[str, str | int | None]      # only the columns to be scored; None means nothing is printed


def line_values(item: LineItem) -> Line:
    return {c: getattr(item, c) for c in LINE_FIELDS}


def _similarity(a: Line, b: Line) -> float:
    x, y = a.get("description"), b.get("description")
    return SequenceMatcher(None, x, y, autojunk=False).ratio() if x and y else 0.0


def match_lines(truth: Sequence[Line], got: Sequence[Line]) -> list[tuple[int, int]]:
    pairs = [(_similarity(t, g), i, j) for i, t in enumerate(truth) for j, g in enumerate(got)]
    pairs.sort(key=lambda p: (-p[0], abs(p[1] - p[2]), p[1]))
    matched: dict[int, int] = {}

    def take(eligible):
        for sim, i, j in pairs:
            if i not in matched and j not in matched.values() and eligible(sim, truth[i], got[j]):
                matched[i] = j

    take(lambda sim, t, g: t.get("taxable_amount") is not None and t.get("taxable_amount") == g.get("taxable_amount"))
    take(lambda sim, t, g: sim >= MIN_SIMILARITY)
    return sorted(matched.items())


@dataclass
class LineScore:
    truth: int
    got: int
    matched: int
    exact: int
    columns: dict[str, tuple[int, int]] = field(default_factory=dict)    # column -> (right, printed), matched lines

    @property
    def perfect(self) -> bool:
        return self.truth == self.got == self.exact


def score_lines(truth: Sequence[Line], got: Sequence[Line]) -> LineScore:
    pairs = match_lines(truth, got)
    columns = {}
    for c in LINE_FIELDS:
        printed = [(truth[i][c], got[j].get(c)) for i, j in pairs if truth[i].get(c) is not None]
        columns[c] = (sum(t == g for t, g in printed), len(printed))
    exact = sum(all(got[j].get(c) == v for c, v in truth[i].items()) for i, j in pairs)
    return LineScore(len(truth), len(got), len(pairs), exact, columns)


def summarise_lines(scores: Sequence[LineScore]) -> dict:
    return {
        "precision": estimate([(s.matched, s.got) for s in scores]),
        "recall": estimate([(s.matched, s.truth) for s in scores]),
        "f1": estimate([(2 * s.matched, s.got + s.truth) for s in scores]),
        "exact_f1": estimate([(2 * s.exact, s.got + s.truth) for s in scores]),
        "columns": {c: estimate([s.columns[c] for s in scores]) for c in LINE_FIELDS},
    }


# --- Whole bills and planted problems --------------------------------------------------------


def needs_no_person(result: BillResult) -> bool:
    """``bill_status`` rests on the critical fields, so a bill can be accepted while, say, the
    buyer's name is still marked for review. Somebody has to look at that bill."""
    return (result.bill_status == result.lines_status == Status.ACCEPT
            and all(f.status == Status.ACCEPT for f in result.fields.values()))


def bill_level(cells: Sequence[Cell], lines: dict[str, LineScore], results: Sequence[BillResult]) -> dict[str, Estimate]:
    header_wrong = {c.doc_id for c in cells if not c.correct}
    untouched = [r.doc_id for r in results if needs_no_person(r)]
    return {
        "no_person_needed": estimate([(needs_no_person(r), 1) for r in results]),
        "untouched_with_field_error": estimate([(b in header_wrong, 1) for b in untouched]),
        "untouched_with_any_error": estimate([(b in header_wrong or not lines[b].perfect, 1) for b in untouched]),
    }


def reasons_on(result: BillResult) -> set[Reason]:
    return set(result.bill_reasons) | set(result.lines_reasons) | {r for f in result.fields.values() for r in f.reasons}


def is_clean(entry: ManifestEntry) -> bool:
    """Nothing planted and nothing hidden: a careful clerk would pass this bill without comment."""
    return (entry.case_type == "clean" and not entry.expected_reasons and not entry.expected_flagged
            and all(t.legible for t in entry.truth.values()))


def caught(entry: ManifestEntry, result: BillResult) -> tuple[bool, bool]:
    """(caught at all, caught with a reason that names the problem). A crash catches nothing."""
    if has_failed(result):
        return False, False
    named = bool(reasons_on(result) & set(entry.expected_reasons))
    held = bool(entry.expected_flagged) and all(result.fields[f].status != Status.ACCEPT for f in entry.expected_flagged)
    return named or held, named


def problem_cases(entries: Sequence[ManifestEntry], results: dict[str, BillResult]) -> dict:
    planted = [e for e in entries if e.case_type != "clean" and (e.expected_reasons or e.expected_flagged)]
    clean = [e for e in entries if is_clean(e)]
    outcome = {e.doc_id: caught(e, results[e.doc_id]) for e in planted}
    by_case = {}
    for case in sorted({e.case_type for e in planted}):
        ids = [e.doc_id for e in planted if e.case_type == case]
        by_case[case] = {"n": len(ids), "caught": sum(outcome[i][0] for i in ids), "named": sum(outcome[i][1] for i in ids)}
    alarms = {e.doc_id: reasons_on(results[e.doc_id]) & DOCUMENT_REASONS for e in clean}
    return {
        "caught": estimate([(outcome[e.doc_id][0], 1) for e in planted]),
        "named": estimate([(outcome[e.doc_id][1], 1) for e in planted]),
        "by_case": by_case,
        "clean_with_problem_reason": estimate([(bool(alarms[e.doc_id]), 1) for e in clean]),
        "clean_sent_to_person": estimate([(not needs_no_person(results[e.doc_id]), 1) for e in clean]),
        "clean_problem_reasons": {r.value: n for r in Reason if (n := sum(r in a for a in alarms.values()))},
    }


def obscured_fields(cells: Sequence[Cell]) -> dict[str, int]:
    hidden = [c for c in cells if c.kind == "obscured"]
    return {"n": len(hidden), "held_back": sum(not c.accepted for c in hidden),
            "accepted_right": sum(c.accepted and c.correct for c in hidden),
            "accepted_wrong": sum(silent(c) for c in hidden)}


# --- Speed --------------------------------------------------------------------------------------


def speed(extractions: Sequence[Extraction]) -> dict[str, dict[str, float]]:
    """Seconds of model time per bill, from the latencies recorded when each call was made."""
    seconds: dict[str, list[float]] = {}
    for x in extractions:
        passes: dict[str, float] = {}
        for c in x.calls:
            name = c.pass_id.split(".")[0]
            passes[name] = passes.get(name, 0.0) + c.latency_s
        if passes:
            seconds.setdefault("bill", []).append(sum(passes.values()))
        for name, s in passes.items():
            seconds.setdefault(name, []).append(s)
    return {name: {"bills": len(s), "median_s": float(np.median(s)), "p95_s": float(np.percentile(s, 95))}
            for name, s in sorted(seconds.items())}
