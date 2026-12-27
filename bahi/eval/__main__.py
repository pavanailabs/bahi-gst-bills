"""One command for every number we publish.

    uv run python -m bahi.eval --replay                        rebuild every table, no model needed
    uv run python -m bahi.eval --endpoint URL --model NAME     read everything again on your server
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ..client import REPO, PatramClient, Recorder, ReplayClient, _safe
from . import freeze
from .compare import compare, other_models
from .runner import MANIFEST, RESULTS, Paths, RunStopped, limited, load_corpus, run_corpus
from .tables import score_target, summarise, write_all

DEFAULT_MODEL_ID = "patram1.5-7b-mlx-4bit"
SCRATCH = REPO / ".cache" / "eval-limited"


def parse(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m bahi.eval", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--endpoint", default="http://127.0.0.1:8077/v1", help="any OpenAI-compatible server")
    p.add_argument("--model", help="the name the server expects (default: ask the server)")
    p.add_argument("--model-id", help="name of the weights and precision in our results (default: --model)")
    p.add_argument("--replay", action="store_true", help="use the recorded calls; needs no model and no GPU")
    p.add_argument("--split", choices=("test", "dev"), default="test")
    p.add_argument("--only", help="comma-separated: target and benchmark names (default: all; for dev, target only)")
    p.add_argument("--limit", type=int, help="first N documents of each set; written to .cache/, never published")
    p.add_argument("--bench-n", type=int, default=100, help="sample size per benchmark (a replay uses the recorded one)")
    return p.parse_args(argv)


def tables_folder(paths: Paths, model_id: str, split: str) -> Path:
    """The published tables are the default build on the test split. Anything else gets its own folder."""
    top = paths.root / "tables"
    return top if (model_id, split) == (DEFAULT_MODEL_ID, "test") else top / f"{_safe(model_id)}-{split}"


def check_freeze(names: list[str], split: str, replay: bool) -> dict:
    """Test data is read live only while the frozen files are unchanged. Benchmarks are test data too."""
    state = freeze.status()
    uses_test = split == "test" or names != ["target"]
    if state["state"] != "matches" and uses_test:
        why = ("there is no results/FREEZE.json" if state["state"] == "missing"
               else "these files changed since the freeze: " + ", ".join(state["changed"][:8]))
        if not replay:
            raise SystemExit(f"Refusing to read test data: {why}.\nFreeze first: uv run python -m bahi.eval.freeze")
        print(f"WARNING: {why}.\n")
    return state


def main(argv: list[str] | None = None, client=None, manifest: Path = MANIFEST, published: Paths = Paths(RESULTS),
         benchmarks: dict | None = None) -> int:
    a = parse(argv)
    if benchmarks is None:
        from benchmarks import ALL as benchmarks
    known = ["target", *benchmarks]
    names = a.only.split(",") if a.only else (known if a.split == "test" else ["target"])
    if unknown := set(names) - set(known):
        raise SystemExit(f"--only takes {', '.join(known)}; got {', '.join(sorted(unknown))}")
    state = check_freeze(names, a.split, a.replay)

    out = published if a.limit is None else Paths(SCRATCH)
    recorder = None
    if a.replay:
        client = ReplayClient(a.model_id or a.model or DEFAULT_MODEL_ID, published.raw)
        recorded = [n for n in names if published.run(client.model_id, a.split if n == "target" else n).exists()]
        for n in sorted(set(names) - set(recorded)):
            print(f"{n}: no recorded run for {client.model_id}, so it is not in the tables")
        names = recorded
        if not names:
            raise SystemExit("Nothing to replay.")
    else:
        recorder = Recorder(out.raw)
        client = client or PatramClient(a.endpoint, a.model, a.model_id)
        client.recorder = recorder

    replay_from = published if a.replay else None
    print(f"Model: {client.model_id}. {'Replaying recorded calls.' if a.replay else 'Live run.'}")
    problems = 0
    for name in names:
        try:
            corpus = load_corpus(name, a.split, manifest, benchmarks, a.bench_n, replay_from, client.model_id)
        except (OSError, ValueError) as exc:       # most likely the benchmark has not been downloaded
            print(f"\n{name}: could not be loaded, skipped: {exc}", file=sys.stderr)
            problems += 1
            continue
        corpus = limited(corpus, a.limit)
        print(f"\n{corpus.name}: {len(corpus.docs)} documents", flush=True)
        try:
            run_corpus(client, corpus, out, published, recorder=recorder, replay=a.replay)
        except RunStopped as exc:
            print(f"\nSTOPPED. {exc}", file=sys.stderr)
            return 1

    # Running one corpus still rebuilds the whole set of test tables from the files already there.
    shown = known if a.split == "test" and a.limit is None else names
    freeze_note = {"state": state["state"], "commit": state["commit"]}
    summary, scored = summarise(out, client.model_id, a.split, manifest, benchmarks, shown, freeze_note)
    if "target" in scored:
        summary["comparisons"] = {
            m: compare(scored["target"], score_target(out, m, a.split, manifest))
            for m in other_models(out, client.model_id, a.split)}
    folder = tables_folder(out, client.model_id, a.split)
    tables = write_all(folder, summary, scored, out)
    print()
    for t in tables:
        print(t.markdown())
    for name, why in summary["not_scored"].items():
        print(f"NOT SCORED: {name}: {why}")
    if summary["target"] and (unread := summary["target"]["bills_without_records"]):
        print(f"WARNING: {len(unread)} bills in the manifest have no record and are not in these tables.")
    print(f"Tables, plot, failure list and summary.json are in {folder}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
