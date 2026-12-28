"""The first version of the reader against the one that searches every page, on the same new bills.

The two differ only on bills of more than one page, so those are shown on their own as well.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import metrics as M
from . import score as S
from .runner import Paths, read_extractions, write_text
from .tables import Table, plain

FIRST = {"test2": "test2-first", "practice": "practice-first"}


def _found_where_none(scored: S.Scored, bills: set[str]) -> str:
    """Values that the reader gives for a field that the bill does not print: the price of searching longer."""
    cells = [c for c in scored.cells["bahi"] if c.doc_id in bills and c.kind != "obscured" and not M.present(c)]
    given = [c for c in cells if c.value is not None]
    return f"{len(given)} of {len(cells)}, {sum(c.accepted for c in given)} accepted"


def versions_table(paths: Paths, model_id: str, split: str, manifest: Path) -> Table | None:
    first = FIRST.get(split)
    if first is None or not paths.run(model_id, first).exists():
        return None
    sides = [(S.score_target(paths, model_id, s, manifest), s) for s in (first, split)]
    old, new = (scored for scored, _ in sides)
    if old.bills != new.bills:
        raise ValueError(f"{first} and {split} were not run on the same bills")
    pages = {e.doc_id: len(e.image_paths) for e in new.entries}
    seconds = [M.seconds_per_bill(read_extractions(paths.extractions(model_id, s)).values()) for _, s in sides]
    rows = []
    for label, bills in (("more than one page", [b for b in new.bills if pages[b] > 1]), ("all bills", new.bills)):
        if not bills:
            continue
        before, after = (S.per_bill(x, "bahi", bills) for x in (old, new))
        for measure, title in S.MEASURES.items():
            if measure in after:
                rows.append([label, len(bills), title, M.estimate(before[measure]), M.estimate(after[measure]),
                             M.paired_difference(after[measure], before[measure])])
        rows.append([label, len(bills), "Values given for fields that are not printed", *(_found_where_none(x, set(bills)) for x in (old, new)), None])
        rows.append([label, len(bills), "Seconds of model time per bill, median", *(f"{np.median([s[b] for b in bills]):.1f}" for s in seconds), None])
    return Table("versions", "First version of the reader against the current one", [
        "Bills", "n", "Measure", "First version", "Current version", "Current minus first"], rows,
        ["Both versions read the same bills with the same prompts, checks and thresholds. The current one searches every "
         "half of every page before it takes an amount as not printed. On one page the two are the same."])


def write_versions(folder: Path, paths: Paths, model_id: str, split: str, manifest: Path) -> list[Table]:
    table = versions_table(paths, model_id, split, manifest)
    if table is None:
        return []
    write_text(folder / "versions.md", table.markdown())
    write_text(folder / "versions.json", json.dumps(plain(table.data()), ensure_ascii=False, indent=1) + "\n")
    return [table]
