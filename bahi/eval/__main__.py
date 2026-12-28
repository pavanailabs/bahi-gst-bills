"""One command for every number we publish.

    uv run python -m bahi.eval --replay                        rebuild every table, no model needed
    uv run python -m bahi.eval --endpoint URL --model-id NAME  read everything again on your server

A replay covers every build of the model that was run (4-bit, 8-bit, BF16). It is
published only while the frozen files are unchanged; otherwise it goes to .cache/.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ..client import REPO, PatramClient, Recorder, ReplayClient, UnnamedBuild, _safe
from . import freeze
from .compare import compare_builds, recorded_builds
from .runner import RESULTS, SETS, Paths, RunStopped, limited, load_corpus, run_corpus
from .tables import summarise, write_all
from .versions import write_versions

DEFAULT_MODEL_ID = "patram1.5-7b-mlx-4bit"
SCRATCH = REPO / ".cache" / "eval-limited"
UNFROZEN = REPO / ".cache" / "eval-unfrozen"


def parse(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m bahi.eval", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--endpoint", default="http://127.0.0.1:8077/v1", help="any OpenAI-compatible server")
    p.add_argument("--model", help="the name the server expects (default: ask the server)")
    p.add_argument("--model-id", help="name of the weights and precision in our results, e.g. patram1.5-7b-bf16-vllm "
                                      "(default: --model; a replay without it covers every recorded build)")
    p.add_argument("--hardware", help="the machine that serves the model, e.g. \"Apple M5 Pro, 64 GB\"; shown beside its speed")
    p.add_argument("--replay", action="store_true", help="use the recorded calls; needs no model and no GPU")
    p.add_argument("--split", choices=tuple(SETS), help="one set of bills (default: every test set; a replay takes those that were run)")
    p.add_argument("--only", help="comma-separated: target and benchmark names (default: all; for dev, target only)")
    p.add_argument("--limit", type=int, help="first N documents of each set; written to .cache/, never published")
    p.add_argument("--bench-n", type=int, default=100, help="sample size per benchmark (a replay uses the recorded one)")
    return p.parse_args(argv)


def tables_folder(paths: Paths, model_id: str, split: str) -> Path:
    """The published tables are the default build on the test split. Anything else gets its own folder."""
    top = paths.root / "tables"
    return top if (model_id, split) == (DEFAULT_MODEL_ID, "test") else top / f"{_safe(model_id)}-{split}"


def check_freeze(uses_test: bool, replay: bool) -> dict:
    """Test data is read live only while the frozen files are unchanged. Benchmarks are test data too."""
    state = freeze.status()
    if state["state"] != "matches" and uses_test:
        why = ("there is no results/FREEZE.json" if state["state"] == "missing"
               else "these files changed since the freeze: " + ", ".join(state["changed"][:8]))
        if not replay:
            raise SystemExit(f"Refusing to read test data: {why}.\nFreeze first: uv run python -m bahi.eval.freeze")
        print(f"WARNING: {why}.\nThe published tables are left as they are; this replay goes to .cache/.\n")
    return state


def builds_to_replay(published: Paths, split: str) -> list[str]:
    """The default build last, so that its tables are the ones printed at the end."""
    return [m for m in recorded_builds(published, split) if m != DEFAULT_MODEL_ID] + [DEFAULT_MODEL_ID]


def read_everything(client, a: argparse.Namespace, names: list[str], out: Paths, published: Paths, manifest: Path,
                    benchmarks: dict) -> int:
    """Run or replay each corpus with one build. Returns how many could not be loaded."""
    recorder = None
    if not a.replay:
        recorder = client.recorder = Recorder(out.raw)
    print(f"Model: {client.model_id}. {'Replaying recorded calls.' if a.replay else 'Live run.'}")
    problems = 0
    for name in names:
        if a.replay and not published.run(client.model_id, a.split if name == "target" else name).exists():
            print(f"{name}: no recorded run for {client.model_id}, so it is not in its tables")
            continue
        try:
            corpus = load_corpus(name, a.split, manifest, benchmarks, a.bench_n, published if a.replay else None, client.model_id)
        except (OSError, ValueError) as exc:       # most likely the benchmark has not been downloaded
            print(f"\n{name}: could not be loaded, skipped: {exc}", file=sys.stderr)
            problems += 1
            continue
        corpus = limited(corpus, a.limit)
        print(f"\n{corpus.name}: {len(corpus.docs)} documents", flush=True)
        run_corpus(client, corpus, out, published, recorder=recorder, replay=a.replay, hardware=a.hardware)
    return problems


def main(argv: list[str] | None = None, client=None, manifest: Path | None = None, published: Paths = Paths(RESULTS),
         benchmarks: dict | None = None) -> int:
    a = parse(argv)
    if benchmarks is None:
        from benchmarks import ALL as benchmarks
    if a.split or a.only or manifest:
        splits = [a.split or "test"]
    elif a.replay:         # the first test and the benchmarks, then the sets that came later; the current version is shown last
        splits = [s for s in ("test", "test2-first", "photo", "test2") if s == "test" or recorded_builds(published, s)]
    else:
        splits = ["test", "photo", "test2"]
    worst = 0
    for split in splits:
        a.split = split
        worst = max(worst, one_set(a, client, manifest or SETS[split].manifest, published, benchmarks))
    return worst


def one_set(a: argparse.Namespace, client, manifest: Path, published: Paths, benchmarks: dict) -> int:
    known = ["target", *benchmarks]
    names = a.only.split(",") if a.only else (known if a.split == "test" else ["target"])
    if unknown := set(names) - set(known):
        raise SystemExit(f"--only takes {', '.join(known)}; got {', '.join(sorted(unknown))}")
    uses_test = not SETS[a.split].development or names != ["target"]
    state = check_freeze(uses_test, a.replay)

    out = published
    if a.limit is not None:
        out = Paths(SCRATCH)
    elif uses_test and state["state"] != "matches":
        out = Paths(UNFROZEN)
    if a.replay:
        chosen = a.model_id or a.model
        models = [chosen] if chosen else builds_to_replay(published, a.split)
        clients = [ReplayClient(m, published.raw) for m in models]
    else:
        try:
            clients = [client or PatramClient(a.endpoint, a.model, a.model_id)]
        except UnnamedBuild as exc:
            raise SystemExit(f"{exc}") from None
    try:
        problems = sum(read_everything(c, a, names, out, published, manifest, benchmarks) for c in clients)
    except RunStopped as exc:
        print(f"\nSTOPPED. {exc}", file=sys.stderr)
        return 1

    # Running one corpus still rebuilds the whole set of published test tables from the files already there.
    shown = known if a.split == "test" and out is published else names
    builds = recorded_builds(out, a.split) if out is published else [
        c.model_id for c in clients if out.run(c.model_id, a.split).exists()]
    quantisation = compare_builds(out, builds, a.split, manifest) if len(builds) > 1 else None
    tables: list = []
    for c in clients:
        found, scored = summarise(out, c.model_id, a.split, manifest, benchmarks, shown, state)
        if scored:
            summary, folder = found | {"quantisation": quantisation}, tables_folder(out, c.model_id, a.split)
            tables = write_all(folder, summary, scored, out) + write_versions(folder, out, c.model_id, a.split, manifest)
    if not tables:
        print("There is no recorded run to build tables from.", file=sys.stderr)
        return 1
    print()
    for t in tables:
        print(t.markdown())
    for name, why in summary["not_scored"].items():
        print(f"NOT SCORED: {name}: {why}")
    if summary["target"] and (unread := summary["target"]["bills_without_records"]):
        print(f"WARNING: {len(unread)} bills in the manifest have no record and are not in these tables.")
    if out.root == UNFROZEN:
        print("NOT THE PUBLISHED RESULT: the frozen files have changed, or were never frozen.")
    print(f"Tables, plot, failure list and summary.json are in {folder}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
