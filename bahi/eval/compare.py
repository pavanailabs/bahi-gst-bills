"""Two builds of the model on the same bills, for example 4-bit against 8-bit.

    uv run python -m bahi.eval.compare patram1.5-7b-mlx-4bit patram1.5-7b-mlx-8bit

Both must have been run already; this reads their records and calls no model.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import metrics as M
from .runner import MANIFEST, Paths, write_text
from .tables import Scored, comparison_table, plain, score_target

MEASURES = {
    "reading_accuracy": (lambda c: c.correct, M.present),
    "coverage": (lambda c: c.accepted, M.present),
    "silent_error": (M.silent, M.everything),
}


def compare(first: Scored, second: Scored) -> dict:
    bills = [b for b in first.bills if b in set(second.bills)]
    kept = set(bills)
    a, b = ([c for c in s.cells["bahi"] if c.doc_id in kept] for s in (first, second))
    values = {(c.doc_id, c.field): c.value for c in b}

    def lines(s: Scored, bill: str):
        return [M.line_values(x) for x in s.results["bahi"][bill].lines]

    out = {"bills": len(bills), "unpaired": sorted(set(first.bills) ^ set(second.bills)),
           "first": {}, "second": {}, "difference": {},
           "values": len(a), "values_differ": sum(c.value != values[c.doc_id, c.field] for c in a),
           "bills_with_different_lines": sum(lines(first, x) != lines(second, x) for x in bills)}
    for name, (hit, among) in MEASURES.items():
        pairs = [M.per_bill(cells, bills, hit, among) for cells in (a, b)]
        out["first"][name], out["second"][name] = (M.estimate(p) for p in pairs)
        out["difference"][name] = M.paired_difference(*pairs)
    return out


def other_models(paths: Paths, model_id: str, split: str) -> list[str]:
    return sorted(p.parent.name for p in (paths.root / "records").glob(f"*/{split}.run.json") if p.parent.name != model_id)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("model_a")
    p.add_argument("model_b")
    p.add_argument("--split", choices=("test", "dev"), default="test")
    a = p.parse_args(argv)
    first, second = (score_target(Paths(), m, a.split, Path(MANIFEST)) for m in (a.model_a, a.model_b))
    result = compare(first, second)
    table = comparison_table(a.model_a, a.model_b, result)
    folder = Paths().root / "tables" / ("" if a.split == "test" else a.split)
    write_text(folder / f"{table.name}.md", table.markdown())
    write_text(folder / f"{table.name}.json", json.dumps(plain(table.data()), ensure_ascii=False, indent=1) + "\n")
    print(table.markdown())


if __name__ == "__main__":
    main()
