"""Fit the per-kind trust thresholds on the development split.

    uv run python -m bahi.verify.fit --extractions <dev extractions.jsonl> --as-of 2026-12-28

For each kind of field, pick the threshold that accepts the most fields while
keeping silent errors (accepted and wrong, including a value invented for an
empty field) at or below the target share of the fields that have a printed
value. Fields that a document check sends to review are not affected by any
threshold and are left out.

Development data can raise a threshold above the cautious value of 0.75, but not lower
it below. Few wrong readings are left near that value, so a lower threshold would rest
on a handful of fields that happened to be right. What the data alone would have allowed
is printed beside it. Nor does it raise a threshold above 0.80, the trust of two agreeing
passes whose token probabilities are unknown, unless a wrong reading calls for it.
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from ..schemas import (FIELDS, CallInfo, Extraction, LineItem, LinesReading, ManifestEntry, Reading, Reason, State,
                       Status, read_manifest)
from .policy import BY_PASSES, POLICY_PATH, decide, load_policy

DEFAULT_MANIFEST = Path(__file__).resolve().parents[2] / "data" / "target" / "manifest.jsonl"
# No threshold goes lower, however clean the development data looks. It is above
# the cap on tied readings (see policy.py).
FLOOR = 0.5
# Two passes that agree, with a fair token probability. The lowest we go for Bahi itself. A single
# read without an identity can never reach it, so the one-pass baselines are fitted from FLOOR up.
CAUTIOUS = 0.75
# The trust of two passes that agree, on a server that gives no token probabilities. Only a wrong
# reading in the data may push a threshold above it: otherwise such a server could accept nothing.
AGREED = BY_PASSES[2]
NOTHING = 1.01


def extraction_from_dict(d: dict) -> Extraction:
    readings = {name: [Reading(**r | {"state": State(r["state"])}) for r in rs] for name, rs in d["readings"].items()}
    lines = [LinesReading(x["pass_id"], [LineItem(**i) for i in x["items"]], x.get("confidence")) for x in d["lines"]]
    return Extraction(d["doc_id"], d["corpus"], d["model_id"], readings, lines, [Reason(r) for r in d["notices"]],
                      list(d["errors"]), [CallInfo(**c) for c in d["calls"]])


def load_extractions(path: str | Path) -> list[Extraction]:
    with open(path, encoding="utf-8") as fh:
        return [extraction_from_dict(json.loads(line)) for line in fh if line.strip()]


def observations(extractions: list[Extraction], truth: dict[str, ManifestEntry], policy: dict,
                 as_of: date) -> dict[str, list[tuple[float | None, bool, bool]]]:
    """Per kind: (trust if a threshold could accept it, is it correct, is a value printed)."""
    for x in extractions:
        entry = truth.get(x.doc_id)
        if x.corpus != "dev" or entry is None or entry.split != "dev":
            raise ValueError(f"{x.corpus}/{x.doc_id} is not in the development split; refusing to fit on it")
    open_policy = policy | {"thresholds": dict.fromkeys(policy["thresholds"], 0.0)}
    seen: dict[str, list] = {}
    for x in extractions:
        result = decide(x, open_policy, as_of)
        for name, field in result.fields.items():
            printed = truth[x.doc_id].truth[name]
            trust = field.trust if field.status == Status.ACCEPT else None
            right = field.value == printed.value and printed.legible      # a guess under a stamp is not a reading
            seen.setdefault(FIELDS[name].kind, []).append((trust, right, printed.value is not None and printed.legible))
    return seen


def trade_off(rows: list[tuple[float | None, bool, bool]], floor: float = FLOOR) -> list[tuple[float, int, int, float]]:
    """(threshold, accepted, wrong, silent error rate) for every threshold worth trying."""
    present = sum(p for _, _, p in rows) or 1
    out = []
    for threshold in sorted({max(t, floor) for t, _, _ in rows if t is not None} | {AGREED, NOTHING}):
        taken = [ok for t, ok, _ in rows if t is not None and t >= threshold]
        wrong = taken.count(False)
        out.append((threshold, len(taken), wrong, wrong / present))
    return out


def pick(table: list[tuple[float, int, int, float]], target: float) -> float:
    """Most accepted within the target; among equals, the highest threshold up to AGREED,
    and above that only where a wrong reading leaves no choice."""
    allowed = [row for row in table if row[3] <= target]
    return max(allowed, key=lambda row: (row[1], row[0] <= AGREED, row[0]))[0]


def fit(extractions: list[Extraction], truth: dict[str, ManifestEntry], policy: dict, as_of: date,
        target: float = 0.005, floor: float = FLOOR) -> dict:
    thresholds = dict(policy["thresholds"])
    for kind, rows in sorted(observations(extractions, truth, policy, as_of).items()):
        table = trade_off(rows, floor)
        usable = sum(t is not None for t, _, _ in rows)
        if not usable:
            print(f"\n{kind}: nothing a threshold could accept; keeping {thresholds[kind]}")
            continue
        thresholds[kind] = pick(table, target)
        present = sum(p for _, _, p in rows)
        print(f"\n{kind}: {len(rows)} fields, {present} with a printed value -> threshold {thresholds[kind]}")
        print("  threshold  accepted  wrong  silent error rate")
        for threshold, accepted, wrong, rate in table:
            print(f"  {threshold:9.4f}  {accepted:8d}  {wrong:5d}  {rate:.2%}")
        free = pick(trade_off(rows), target)
        if free < thresholds[kind]:
            between = [ok for t, ok, _ in rows if t is not None and free <= t < thresholds[kind]]
            print(f"  note: the data alone would allow {free}, for {len(between)} more accepted "
                  f"({between.count(False)} wrong); kept at the cautious {thresholds[kind]}")
        if present and 1 / present > target:
            print(f"  note: {present} fields cannot certify a {target:.1%} rate; one error is {1 / present:.1%}")
    return policy | {"fitted": True, "target": target, "floor": floor, "documents": len(extractions),
                     "thresholds": thresholds}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--extractions", required=True, help="development extractions, one JSON object per line")
    ap.add_argument("--manifest", default=DEFAULT_MANIFEST)
    ap.add_argument("--target", type=float, default=0.005)
    ap.add_argument("--floor", type=float, default=CAUTIOUS, help="no threshold goes below this")
    ap.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    ap.add_argument("--out", default=POLICY_PATH, type=Path)
    args = ap.parse_args(argv)
    truth = {e.doc_id: e for e in read_manifest(args.manifest, split="dev")}
    fitted = fit(load_extractions(args.extractions), truth, load_policy(), args.as_of, args.target, args.floor)
    args.out.write_text(json.dumps(fitted, indent=2) + "\n", encoding="utf-8")
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
