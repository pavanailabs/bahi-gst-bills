"""Stage one: read documents with every system and write what each one answered.

A live run asks the endpoint and records every call. A replay answers the same
questions from the recorded calls. Both write the same files:

    results/raw/<model_id>/<corpus>.jsonl                 calls (written by Recorder)
    results/extractions/<model_id>/<corpus>.jsonl         what each pass read
    results/records/<model_id>/<corpus>.<system>.jsonl    what each system decided
    results/records/<model_id>/<corpus>.run.json          sample, hardware, thresholds, calls that failed

The tables are built from these files alone (see tables.py).
"""

from __future__ import annotations

import importlib.util
import json
import math
import os
import shutil
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from datetime import date
from pathlib import Path

from ..client import RAW_DIR, REPO, Recorder, _safe
from ..pipeline import accept_everything, load_pages, one_pass, run_bill
from ..schemas import (FIELD_NAMES, BillResult, CallInfo, Extraction, LineItem, LinesReading, Reading, Reason, State,
                       read_manifest)
from . import metrics as M

AS_OF = date(2026, 12, 28)
SYSTEMS = ("bahi", "patram_single_pass", "patram_single_pass_checked", "ocr_rules", "ocr_rules_checked")
BENCH_SEED = 20261228
MAX_LOST = 3                      # give up when the endpoint is unreachable for this many documents in a row
RESULTS = REPO / "results"
MANIFEST = REPO / "data" / "target" / "manifest.jsonl"


@dataclass(frozen=True)
class BillSet:
    """A set of labelled bills, and the version of the reader that reads it."""
    manifest: Path
    split: str                    # as the manifest names it
    every_page: bool              # False: the first version, see bahi.extract.extract_bill
    development: bool = False
    photographed: bool = False    # by hand, so a page may be missing; such a bill is left out and named


_SECOND, _PHOTO = (REPO / "data" / d / "manifest.jsonl" for d in ("second", "photo"))
SETS = {
    "dev": BillSet(MANIFEST, "dev", False, development=True),
    "test": BillSet(MANIFEST, "test", False),
    "practice-first": BillSet(_SECOND, "practice", False, development=True),
    "practice": BillSet(_SECOND, "practice", True, development=True),
    "test2-first": BillSet(_SECOND, "test2", False),
    "test2": BillSet(_SECOND, "test2", True),
    "photo": BillSet(_PHOTO, "photo", True, photographed=True),
}


class RunStopped(RuntimeError):
    """The run did not finish. Nothing was published; answers already received stay cached."""


@dataclass(frozen=True)
class Paths:
    root: Path = RESULTS

    @property
    def raw(self) -> Path:
        return self.root / RAW_DIR.name

    def extractions(self, model_id: str, corpus: str) -> Path:
        return self.root / "extractions" / _safe(model_id) / f"{corpus}.jsonl"

    def records(self, model_id: str, corpus: str, system: str) -> Path:
        return self.root / "records" / _safe(model_id) / f"{corpus}.{system}.jsonl"

    def run(self, model_id: str, corpus: str) -> Path:
        return self.root / "records" / _safe(model_id) / f"{corpus}.run.json"


@dataclass(frozen=True)
class Doc:
    doc_id: str
    load: Callable[[], list[bytes]]


@dataclass(frozen=True)
class Corpus:
    name: str                     # also the name of its files
    docs: list[Doc]
    fields: tuple[str, ...] = FIELD_NAMES
    lines: bool = True
    seed: int | None = None       # benchmarks: how the sample was drawn
    every_page: bool = True       # makes no difference to one page, which is all that the benchmarks have


def target_corpus(manifest: Path, split: str) -> Corpus:
    docs = []
    for e in read_manifest(manifest, SETS[split].split):
        paths = [manifest.parent / p for p in e.image_paths]
        if SETS[split].photographed and (missing := [p.name for p in paths if not p.exists()]):
            print(f"  {e.doc_id} is left out: there is no photo {', '.join(missing)}")
            continue
        docs.append(Doc(e.doc_id, lambda paths=paths: [page for p in paths for page in load_pages(p)]))
    return Corpus(split, docs, every_page=SETS[split].every_page)


def benchmark_corpus(bench, n: int, seed: int, need_images: bool) -> Corpus:
    loaded = bench.load(n, seed)
    if need_images and not all(d.images for d in loaded):
        raise ValueError("the images are not here; download them with: uv run python -m benchmarks.download")
    docs = [Doc(d.doc_id, lambda d=d: d.images) for d in loaded]
    return Corpus(bench.name, docs, tuple(bench.fields), bench.has_lines, seed)


# --- Files -------------------------------------------------------------------------


def write_text(path: Path, text: str) -> None:
    """Replace the file in one step, so an interrupted run never leaves half of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def read_records(path: Path) -> dict[str, BillResult]:
    with open(path, encoding="utf-8") as fh:
        return {r.doc_id: r for r in map(BillResult.from_json, filter(str.strip, fh))}


def _extraction_json(x: Extraction) -> str:
    d = asdict(x)
    for call in d["calls"]:
        call["cached"] = False    # which run first paid for a call is not a result, and would differ in a replay
    return json.dumps(d, ensure_ascii=False) + "\n"


def extraction_from_json(line: str) -> Extraction:
    d = json.loads(line)
    d["readings"] = {k: [Reading(**r | {"state": State(r["state"])}) for r in v] for k, v in d["readings"].items()}
    d["lines"] = [LinesReading(x["pass_id"], [LineItem(**i) for i in x["items"]], x["confidence"]) for x in d["lines"]]
    d["notices"] = [Reason(r) for r in d["notices"]]
    d["calls"] = [CallInfo(**c) for c in d["calls"]]
    return Extraction(**d)


def read_extractions(path: Path) -> dict[str, Extraction]:
    with open(path, encoding="utf-8") as fh:
        return {x.doc_id: x for x in map(extraction_from_json, filter(str.strip, fh))}


# --- One document --------------------------------------------------------------------


class WatchedClient:
    """Passes calls through and notes the ones that failed, even when extraction copes with it."""

    def __init__(self, inner):
        self.inner = inner
        self.model_id = inner.model_id
        self.failed: list[tuple[str, str]] = []
        self.unreachable: set[str] = set()       # documents that met a dead endpoint

    def read(self, images, prompt, max_tokens, tag):
        try:
            return self.inner.read(images, prompt, max_tokens, tag)
        except Exception as exc:
            self.failed.append((tag.doc_id, tag.pass_id))
            if str(exc).startswith("cannot reach"):
                self.unreachable.add(tag.doc_id)
            raise


def policies() -> dict[str, dict]:
    """A trust score means something different for one read than for three, so each system with
    checks has thresholds fitted on its own development output. The rules are the same for all."""
    from baselines.fit import baseline_thresholds

    from ..verify.policy import load_policy

    shared = load_policy()
    return {"bahi": shared} | {s: shared | own for s, own in baseline_thresholds().items()}


def _complete(result: BillResult, corpus: Corpus) -> BillResult:
    missing = [f for f in corpus.fields if f not in result.fields]
    if missing:
        raise ValueError(f"no result for {', '.join(missing)}")
    return result


def can_run_ocr() -> bool:
    return shutil.which("tesseract") is not None and importlib.util.find_spec("cv2") is not None


def read_document(client, doc: Doc, corpus: Corpus, policy: dict[str, dict], recorded_ocr: bool,
                  ocr_root: Path) -> tuple[dict[str, BillResult], dict[str, Extraction]]:
    """Every system on one document. A system that fails gets a failed result, never a gap."""
    from baselines.ocr_rules import extract_ocr

    from ..verify import decide

    results: dict[str, BillResult] = {}
    seen: dict[str, Extraction] = {}

    def attempt(system: str, work: Callable[[], BillResult]) -> None:
        try:
            result = _complete(work(), corpus)
            result.system = system            # decide() labels everything "bahi"
        except ImportError:                   # a missing package is not a misread document
            raise
        except Exception as exc:              # reported, recorded and scored as a miss
            why = f"{type(exc).__name__}: {exc}"
            print(f"    FAILED {system} on {doc.doc_id}: {why}", flush=True)
            result = M.failed_result(doc.doc_id, corpus.name, system, client.model_id, corpus.fields, why)
        results[system] = result

    def bahi() -> BillResult:
        result, seen["patram"] = run_bill(client, doc.doc_id, corpus.name, images, fields=corpus.fields,
                                          lines=corpus.lines, policy=policy["bahi"], as_of=AS_OF,
                                          every_page=corpus.every_page)
        return result

    def first_pass() -> Extraction:
        """Bahi's own first read. Only a failure there leaves nothing to take; a later call that
        fails costs Bahi one answer and this baseline nothing."""
        if "patram" not in seen:
            raise ValueError("there is no first read, see bahi")
        return one_pass(seen["patram"])

    def ocr() -> BillResult:
        seen["ocr"] = extract_ocr(images, doc.doc_id, corpus.name, fields=corpus.fields, lines=corpus.lines,
                                  replay=recorded_ocr, root=ocr_root)
        return accept_everything(seen["ocr"], "ocr_rules")

    def checked(system: str, extraction: Extraction) -> BillResult:
        return decide(extraction, policy=policy[system], as_of=AS_OF)

    images = doc.load()
    attempt("bahi", bahi)
    attempt("patram_single_pass", lambda: accept_everything(first_pass(), "patram_single_pass"))
    attempt("patram_single_pass_checked", lambda: checked("patram_single_pass_checked", first_pass()))
    attempt("ocr_rules", ocr)
    attempt("ocr_rules_checked", lambda: checked("ocr_rules_checked", seen["ocr"]))
    return results, seen


# --- One corpus -------------------------------------------------------------------------


def _failures(records: dict[str, dict[str, BillResult]]) -> set[tuple[str, str]]:
    return {(system, r.doc_id) for system, by_doc in records.items() for r in by_doc.values() if M.has_failed(r)}


def _same(old, new) -> bool:
    """Equal but for the last digits of a number (computers round differently) and for the seconds (a replay
    without the benchmark images skips the questions about turned pages, and with them their time)."""
    if isinstance(old, dict) and isinstance(new, dict):
        return old.keys() == new.keys() and all(_same(old[k], new[k]) for k in old if k != "seconds")
    if isinstance(old, (list, tuple)) and isinstance(new, (list, tuple)):
        return len(old) == len(new) and all(map(_same, old, new))
    if isinstance(old, float) and isinstance(new, float):
        return math.isclose(old, new, rel_tol=1e-9, abs_tol=1e-12)
    return old == new


def _check_replay(corpus: Corpus, results: dict, failed_calls: list, published: Paths, model_id: str) -> None:
    """A replay may only fail where the recorded run failed."""
    run = json.loads(published.run(model_id, corpus.name).read_text(encoding="utf-8"))
    recorded_calls = {tuple(c) for c in run["failed_calls"]}
    before = {s: read_records(published.records(model_id, corpus.name, s)) for s in SYSTEMS}
    new_calls = sorted(set(failed_calls) - recorded_calls)
    new_failures = sorted(_failures(results) - _failures(before))
    if new_calls or new_failures:
        lines = [f"  {system}: {doc_id}" for system, doc_id in new_failures] + [f"  {d}: call {p}" for d, p in new_calls]
        raise RunStopped(f"{corpus.name}: this code cannot replay the recorded run; nothing was written.\n"
                         + "\n".join(lines[:20]))
    for system, doc_id in _failures(results):       # keep the original error, not "was not recorded"
        results[system][doc_id] = before[system][doc_id]
    pairs = [(before[s].get(d), r) for s in SYSTEMS for d, r in results[s].items()]
    changed = sum(old is None or not _same(asdict(old), asdict(new)) for old, new in pairs)
    print(f"  {corpus.name}: {len(pairs)} result records rebuilt, {changed} differ from the committed ones")


def run_corpus(client, corpus: Corpus, out: Paths, published: Paths, *, recorder: Recorder | None = None,
               replay: bool = False, hardware: str | None = None) -> None:
    """Read every document and write the files. A replay is compared with the published run."""
    watched = WatchedClient(client)
    policy = policies()
    results: dict[str, dict[str, BillResult]] = {s: {} for s in SYSTEMS}
    extractions: list[Extraction] = []
    recorded_ocr = replay or not can_run_ocr()
    if recorded_ocr and not replay:
        print("  Tesseract or OpenCV is not installed here, so the OCR baseline uses its recorded text.")
    ocr_root = (published if recorded_ocr else out).raw
    lost = 0
    started = time.monotonic()
    for i, doc in enumerate(corpus.docs, 1):
        by_system, seen = read_document(watched, doc, corpus, policy, recorded_ocr, ocr_root)
        for system, result in by_system.items():
            results[system][doc.doc_id] = result
        extractions += seen.values()
        lost = lost + 1 if doc.doc_id in watched.unreachable else 0
        if not replay:
            _progress(corpus.name, i, len(corpus.docs), doc.doc_id, by_system["bahi"], seen.get("patram"), started)
            if lost >= MAX_LOST:
                raise RunStopped(f"{corpus.name}: the endpoint was unreachable for {lost} documents in a row. "
                                 "Nothing was published. Run the same command again to continue.")
    if replay:
        _check_replay(corpus, results, watched.failed, published, client.model_id)
        hardware = json.loads(published.run(client.model_id, corpus.name).read_text(encoding="utf-8")).get("hardware")
    run = {"corpus": corpus.name, "documents": len(corpus.docs), "seed": corpus.seed, "hardware": hardware,
           "thresholds": {s: {k: p.get(k) for k in ("fitted", "target", "documents", "thresholds")}
                          for s, p in policy.items()},
           "failed_calls": sorted(set(watched.failed))}
    _write_corpus(client.model_id, corpus, results, extractions, run, out, recorder)


def _write_corpus(model_id: str, corpus: Corpus, results: dict, extractions: list, run: dict, out: Paths,
                  recorder: Recorder | None) -> None:
    if recorder:
        recorder.write()
    for reader in sorted({x.model_id for x in extractions}):          # Patram, and the OCR engine
        write_text(out.extractions(reader, corpus.name),
                   "".join(_extraction_json(x) for x in extractions if x.model_id == reader))
    for system, by_doc in results.items():
        write_text(out.records(model_id, corpus.name, system), "".join(r.to_json() + "\n" for r in by_doc.values()))
    write_text(out.run(model_id, corpus.name), json.dumps(run, indent=1) + "\n")
    failed = _failures(results)
    if failed:
        print(f"  {corpus.name}: {len(failed)} failures, scored as misses: "
              + ", ".join(f"{d} ({s})" for s, d in sorted(failed)))


def _progress(corpus: str, i: int, n: int, doc_id: str, result: BillResult, extraction: Extraction | None,
              started: float) -> None:
    calls = extraction.calls if extraction else []
    model_s = sum(c.latency_s for c in calls)
    cached = sum(c.cached for c in calls)
    elapsed = time.monotonic() - started
    print(f"  {corpus} {i}/{n} {doc_id}: {model_s:.1f} s of model time in {len(calls)} calls ({cached} cached), "
          f"{result.bill_status.value}; {elapsed / i:.1f} s per bill so far, "
          f"about {elapsed / i * (n - i) / 60:.0f} min left", flush=True)


def limited(corpus: Corpus, limit: int | None) -> Corpus:
    return corpus if limit is None else replace(corpus, docs=corpus.docs[:limit])


def load_corpus(name: str, split: str, manifest: Path, benchmarks: dict, bench_n: int, replay_from: Paths | None,
                model_id: str) -> Corpus:
    """A replay draws the same benchmark sample as the recorded run."""
    if name == "target":
        return target_corpus(manifest, split)
    n, seed = bench_n, BENCH_SEED
    if replay_from is not None:
        run = json.loads(replay_from.run(model_id, name).read_text(encoding="utf-8"))
        n, seed = run["documents"], run["seed"]
    return benchmark_corpus(benchmarks[name], n, seed, need_images=replay_from is None)
