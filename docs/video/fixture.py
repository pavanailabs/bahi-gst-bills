"""A batch for trying the video build, made without the model from the recorded development reads.

    uv run python -m docs.video.fixture --out <new folder>

The results are the recorded ones (results/raw), answered by ReplayClient and put through the
pipeline as the app would. A video built from it is marked DRAFT.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.store import Batch
from bahi import pipeline
from bahi.client import ReplayClient
from bahi.eval.runner import AS_OF

REPO = Path(__file__).resolve().parents[2]
MODEL = "patram1.5-7b-mlx-4bit"
DOCS = ("dev-025", "dev-010", "dev-014", "dev-005", "dev-016", "dev-012", "dev-020", "dev-041")


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m docs.video.fixture", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        raise SystemExit("--out is not empty")
    target = REPO / "data" / "target"
    images = {d: next((target / "dev").glob(f"{d}.*")) for d in DOCS}
    batch, _ = Batch.create(args.out / "draft", "Draft", [(f.name, f.read_bytes()) for f in images.values()])
    client = ReplayClient(MODEL)
    for doc, bill in zip(images, batch.bills):
        pages = pipeline.load_pages(batch.source(bill))
        batch.save_pages(bill["id"], pages)
        result, extraction = pipeline.run_bill(client, doc, "dev", pages, as_of=AS_OF)
        result.doc_id = bill["id"]
        result.seconds = round(result.seconds or sum(c.latency_s for c in extraction.calls), 1)
        batch.add_result(result, {n: [[r.pass_id, r.state, r.raw] for r in rs]
                                  for n, rs in extraction.readings.items()})
        print(f"{bill['filename']}: {result.seconds} s, {[r.value for r in result.bill_reasons]}")
    (args.out / "fixture.json").write_text(json.dumps({"from": "results/raw", "docs": DOCS}), encoding="utf-8")


if __name__ == "__main__":
    main()
