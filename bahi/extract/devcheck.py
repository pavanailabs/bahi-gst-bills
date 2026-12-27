"""How well do the two reads do on the development bills? Used to tune prompts.

    uv run python -m bahi.extract.devcheck --limit 10
    uv run python -m bahi.extract.devcheck --limit 60 --out dev.jsonl     # then: bahi.verify.fit --extractions dev.jsonl

Only the development split is ever loaded. The numbers for the write-up come from
``bahi.eval``, not from here.
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

from ..client import DEFAULT_CACHE, REPO, PatramClient
from ..pipeline import load_pages
from ..schemas import FIELD_NAMES, LINE_FIELDS, Extraction, ManifestEntry, Reading, State, TruthField, read_manifest
from . import extract_bill

MANIFEST = REPO / "data" / "target" / "manifest.jsonl"


def right(reading: Reading, truth: TruthField) -> bool:
    if truth.value is None:
        return reading.state == State.ABSENT
    return reading.state == State.PRESENT and reading.value == truth.value


def same(a: Reading, b: Reading) -> bool:
    return a.state == b.state != State.UNREADABLE and a.value == b.value


def majority(reads: list[Reading]) -> Reading | None:
    """An answer that at least two passes gave."""
    return next((a for i, a in enumerate(reads) if any(same(a, b) for b in reads[i + 1:])), None)


def show(reading: Reading | None) -> str:
    if reading is None:
        return "not read"
    return repr(reading.raw) if reading.state == State.PRESENT else str(reading.state)


def check_fields(entry: ManifestEntry, ex: Extraction, tally: dict[str, Counter]) -> None:
    for name in FIELD_NAMES:
        truth, reads = entry.truth[name], {r.pass_id: r for r in ex.readings[name]}
        p1, p2 = reads["p1"], reads.get("p2")       # a failed call leaves no reading
        if not truth.legible:
            print(f"  {entry.doc_id} {name}: not legible; p1 {show(p1)}, p2 {show(p2)}")
            continue
        ok1, ok2, agree = right(p1, truth), p2 is not None and right(p2, truth), p2 is not None and same(p1, p2)
        most = majority(ex.readings[name])
        tally[name].update(n=1, p1=ok1, p2=ok2, agree=agree, agree_wrong=agree and not ok1, reread="p3" in reads,
                           most=most is not None and right(most, truth), most_wrong=most is not None and not right(most, truth))
        if not (ok1 and ok2) or (most and not right(most, truth)):
            mark = "BOTH WRONG" if agree else "p1 wrong" if ok2 else "p2 wrong" if ok1 else "differ, both wrong"
            third = f", p3 {show(reads['p3'])}" if "p3" in reads else ""
            print(f"  {entry.doc_id} {name}: {mark}; truth {truth.raw!r}, p1 {show(p1)}, p2 {show(p2)}{third}")


def check_lines(entry: ManifestEntry, ex: Extraction, cells: Counter) -> None:
    for reading in ex.lines:
        cells[f"{reading.pass_id} bills"] += 1
        if len(reading.items) != len(entry.lines):
            print(f"  {entry.doc_id} {reading.pass_id} lines: read {len(reading.items)} of {len(entry.lines)} rows")
            continue
        cells[f"{reading.pass_id} row count right"] += 1
        for i, (got, truth) in enumerate(zip(reading.items, entry.lines), 1):
            for col in LINE_FIELDS:
                want, have = getattr(truth, col), getattr(got, col)
                cells[f"{reading.pass_id} {col} n"] += 1
                cells[f"{reading.pass_id} {col} ok"] += want == have
                if want != have:
                    print(f"  {entry.doc_id} {reading.pass_id} row {i} {col}: truth {want!r}, read {have!r} from {got.raw.get(col)!r}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--endpoint", default="http://127.0.0.1:8077/v1")
    p.add_argument("--cache-dir", default=DEFAULT_CACHE, help="use an empty folder to time every call afresh")
    p.add_argument("--out", type=Path, help="write the readings here, one bill per line")
    p.add_argument("--docs", nargs="*", help="only these development bills")
    a = p.parse_args()
    client = PatramClient(a.endpoint, cache_dir=a.cache_dir)
    entries = [e for e in read_manifest(MANIFEST, "dev") if not a.docs or e.doc_id in a.docs][:a.limit]
    tally: dict[str, Counter] = defaultdict(Counter)
    cells, seconds, notices, written = Counter(), defaultdict(list), [], []
    for entry in entries:
        pages = [page for path in entry.image_paths for page in load_pages(MANIFEST.parent / path)]
        ex = extract_bill(client, entry.doc_id, "dev", pages)
        written.append(json.dumps(asdict(ex), ensure_ascii=False) + "\n")
        print(f"{entry.doc_id} {entry.layout}, {entry.degradation} ({entry.severity}), {entry.case_type}: "
              f"{sum(c.latency_s for c in ex.calls):.1f} s, {len(ex.calls)} calls")
        for error in ex.errors:
            print(f"  {entry.doc_id} error: {error}")
        check_fields(entry, ex, tally)
        check_lines(entry, ex, cells)
        if ex.notices or entry.case_type == "injection":
            notices.append(f"{entry.doc_id} ({entry.case_type}): {', '.join(ex.notices) or 'missed'}")
        by_pass = Counter()
        for c in ex.calls:
            by_pass["p1.lines" if c.pass_id == "p1.lines" else c.pass_id.split(".")[0]] += c.latency_s
        for name in ("p1", "p1.lines", "p2", "p3"):
            seconds[name].append(by_pass[name])
        seconds["total"].append(sum(by_pass.values()))

    if a.out:
        a.out.write_text("".join(written), encoding="utf-8")
    print(f"\n{'field':<18}{'bills':>6}{'p1':>8}{'p2':>8}{'agree':>8}{'agree, wrong':>14}{'re-read':>9}{'2 agree, right':>16}{'2 agree, wrong':>16}")
    total = sum(tally.values(), Counter())
    for name, t in [*((n, tally[n]) for n in FIELD_NAMES), ("all", total)]:
        if t["n"]:
            print(f"{name:<18}{t['n']:>6}{t['p1'] / t['n']:>8.1%}{t['p2'] / t['n']:>8.1%}"
                  f"{t['agree'] / t['n']:>8.1%}{t['agree_wrong']:>14}{t['reread']:>9}"
                  f"{t['most'] / t['n']:>16.1%}{t['most_wrong']:>16}")
    for pid in ("p1", "p3"):
        if cells[f"{pid} bills"]:
            columns = ", ".join(f"{c} {cells[f'{pid} {c} ok'] / max(1, cells[f'{pid} {c} n']):.1%}" for c in LINE_FIELDS)
            print(f"\nlines {pid}: row count right on {cells[f'{pid} row count right']} of {cells[f'{pid} bills']}; {columns}")
    print("\ninjection notices:", "; ".join(notices) or "none")
    print("seconds per bill (median): " + ", ".join(f"{k} {statistics.median(v):.1f}" for k, v in seconds.items()))


if __name__ == "__main__":
    main()
