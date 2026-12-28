"""Builds of the same model on the same bills: the official BF16 weights, 8-bit, 4-bit.

Every build that has records for the split is compared with every other one, on the
bills that all of them read. Records are read, no model is called.
"""

from __future__ import annotations

import json
import re
from itertools import combinations
from pathlib import Path

import numpy as np

from . import metrics as M
from . import score as S
from .runner import Paths, read_extractions

ONE_PASS = "patram_single_pass"


def bits(model_id: str) -> int:
    """How precise a build is, going by its name; 0 when the name does not say."""
    found = re.search(r"(?i)bf(16)|(\d+)[-_ ]?bit", model_id)
    return int(found[1] or found[2]) if found else 0


def recorded_builds(paths: Paths, split: str) -> list[str]:
    """Most precise first, so that differences read as "what quantising changed"."""
    found = [p.parent.name for p in (paths.root / "records").glob(f"*/{split}.run.json")]
    return sorted(found, key=lambda m: (-bits(m), m))


def compare_builds(paths: Paths, models: list[str], split: str, manifest: Path) -> dict | None:
    """None when there is only one build, or no bill that all of them read."""
    scored = {m: S.score_target(paths, m, split, manifest) for m in sorted(models, key=lambda m: (-bits(m), m))}
    seconds = {m: M.seconds_per_bill(read_extractions(paths.extractions(m, split)).values()) for m in scored}
    return compare_scored(scored, seconds)


def compare_scored(scored: dict[str, S.Scored], seconds: dict[str, dict[str, float]]) -> dict | None:
    shared = set.intersection(*(set(s.bills) & set(seconds[m]) for m, s in scored.items()))
    bills = [b for b in next(iter(scored.values())).bills if b in shared]
    if len(scored) < 2 or not bills:
        return None
    rows = {m: S.per_bill(s, "bahi", bills) for m, s in scored.items()}
    return {
        "bills": len(bills),
        "left_out": sorted(set().union(*(s.bills for s in scored.values())) - shared),
        "builds": {m: {"measures": {k: M.estimate(v) for k, v in rows[m].items()},
                       "seconds_mean": float(np.mean([seconds[m][b] for b in bills])),
                       "seconds_median": float(np.median([seconds[m][b] for b in bills])),
                       "hardware": s.run.get("hardware")} for m, s in scored.items()},
        "pairs": [_pair(scored, rows, seconds, bills, better, other) for better, other in combinations(scored, 2)],
        "one_pass": _one_pass(scored, bills),
    }


def _one_pass(scored: dict[str, S.Scored], bills: list[str]) -> dict | None:
    """The same comparison for the plain pass: a baseline that suffers more from low precision flatters Bahi."""
    if not all(ONE_PASS in s.results for s in scored.values()):
        return None
    rows = {m: S.per_bill(s, ONE_PASS, bills) for m, s in scored.items()}
    return {"builds": {m: {k: M.estimate(v) for k, v in r.items()} for m, r in rows.items()},
            "pairs": [S.compare(rows[other], rows[better]) for better, other in combinations(scored, 2)]}


def _pair(scored: dict[str, S.Scored], rows: dict, seconds: dict, bills: list[str], better: str, other: str) -> dict:
    """The less precise build minus the more precise one."""
    values = {m: {(c.doc_id, c.field): c.value for c in scored[m].cells["bahi"]} for m in (better, other)}
    keys = [k for k in values[better] if k[0] in set(bills)]
    machines = {scored[m].run.get("hardware") for m in (better, other)}
    times = [[(seconds[m][b], 1) for b in bills] for m in (other, better)]
    return {
        "first": other, "second": better, "measures": S.compare(rows[other], rows[better]),
        # Seconds on two machines say nothing about precision.
        "seconds": M.paired_difference(*times) if len(machines) == 1 and None not in machines else None,
        "values": len(keys), "values_differ": sum(values[better][k] != values[other][k] for k in keys),
        "tables_differ": sum(_lines(scored[better], b) != _lines(scored[other], b) for b in bills),
    }


def _lines(scored: S.Scored, bill: str) -> str:
    return json.dumps([M.line_values(x) for x in scored.results["bahi"][bill].lines])
