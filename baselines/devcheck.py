"""Per-field accuracy of the OCR baseline on development bills only.

    uv run python -m baselines.devcheck [--errors] [--replay]
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bahi.client import REPO
from bahi.schemas import FIELD_NAMES, LINE_FIELDS, read_manifest

from .ocr_rules import extract_ocr

MANIFEST = REPO / "data" / "target" / "manifest.jsonl"


def outcome(truth, value) -> str:
    if truth == value:
        return "correct"
    if value is None:
        return "missed"
    return "invented" if truth is None else "wrong"


def line_scores(truth, predicted) -> Counter:
    """Items pair up by taxable amount; then count the cells that agree."""
    counts = Counter(truth=len(truth), predicted=len(predicted))
    left = list(predicted)
    for t in truth:
        match = next((p for p in left if p.taxable_amount == t.taxable_amount), None)
        if match is None:
            continue
        left.remove(match)
        counts["matched"] += 1
        counts.update(name for name in LINE_FIELDS if getattr(match, name) == getattr(t, name))
    return counts


def pct(n: int, d: int) -> str:
    return f"{100 * n / d:5.1f}%" if d else "   - "


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--manifest", type=Path, default=MANIFEST)
    args.add_argument("--errors", action="store_true", help="list every mistake")
    args.add_argument("--replay", action="store_true")
    opts = args.parse_args()
    entries = list(read_manifest(opts.manifest, split="dev"))

    def run(entry):
        paths = [opts.manifest.parent / p for p in entry.image_paths]
        images = [] if opts.replay else [p.read_bytes() for p in paths]
        return entry, extract_ocr(images, entry.doc_id, "dev", replay=opts.replay)

    with ThreadPoolExecutor(1) as pool:
        results = list(pool.map(run, entries))

    fields = {n: Counter() for n in FIELD_NAMES}
    groups: dict[str, Counter] = defaultdict(Counter)
    lines: Counter = Counter()
    for entry, extraction in results:
        for name in FIELD_NAMES:
            truth, reading = entry.truth[name], extraction.readings[name][0]
            if not truth.legible:
                continue
            result = outcome(truth.value, reading.value)
            fields[name][result] += 1
            if truth.value is not None:
                fields[name]["present"] += 1
                fields[name]["present_correct"] += result == "correct"
                for key in (f"layout {entry.layout}", f"degradation {entry.degradation}"):
                    groups[key].update(n=1, ok=result == "correct")
            if opts.errors and result != "correct":
                print(f"  {entry.doc_id} {entry.layout}/{entry.degradation} {name}: {result}: "
                      f"truth={truth.value!r} got={reading.value!r} raw={reading.raw!r}")
        scores = line_scores(entry.lines, extraction.lines[0].items)
        lines.update(scores)
        if opts.errors and scores["matched"] != scores["truth"]:
            print(f"  {entry.doc_id} {entry.layout}/{entry.degradation} lines: "
                  f"{scores['matched']}/{scores['truth']} matched, {scores['predicted']} read")

    print(f"{len(results)} development bills, OCR {sum(x.calls[0].latency_s for _, x in results) / max(1, len(results)):.2f} s per bill")
    print(f"{'field':18}{'all':>7}{'printed':>9}{'missed':>8}{'wrong':>7}{'invented':>9}")
    for name, c in fields.items():
        total = c["correct"] + c["missed"] + c["wrong"] + c["invented"]
        print(f"{name:18}{pct(c['correct'], total):>7}{pct(c['present_correct'], c['present']):>9}"
              f"{c['missed']:8}{c['wrong']:7}{c['invented']:9}")
    total = sum(c["correct"] + c["missed"] + c["wrong"] + c["invented"] for c in fields.values())
    present = sum(c["present"] for c in fields.values())
    print(f"{'ALL':18}{pct(sum(c['correct'] for c in fields.values()), total):>7}"
          f"{pct(sum(c['present_correct'] for c in fields.values()), present):>9}")
    print(f"lines: recall {pct(lines['matched'], lines['truth'])}, precision {pct(lines['matched'], lines['predicted'])}")
    print("  cells among matched: " + ", ".join(f"{n} {pct(lines[n], lines['matched']).strip()}" for n in LINE_FIELDS))
    for key in sorted(groups):
        print(f"  {key:30}{pct(groups[key]['ok'], groups[key]['n'])}")


if __name__ == "__main__":
    main()
