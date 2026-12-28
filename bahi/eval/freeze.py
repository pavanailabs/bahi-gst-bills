"""Freeze the pipeline before the test set is read.

    uv run python -m bahi.eval.freeze

writes results/FREEZE.json: the commit, and the SHA-256 of every file that can
change a result. The runner refuses a live run on test data unless the files
still match, so prompts and thresholds cannot be tuned after seeing test results, and a
replay with changed files does not touch the published tables. Freezing again
needs --reason; every freeze stays in the file, with whether test data had been
read by then, and is named under each test table.

Scoring is frozen too. What is built on it is not (tables.py, compare.py, plot.py,
__main__.py), so that a note can be corrected between two precisions of one run. Those
files also select and group: the breakdowns, the equal-coverage table and the build
comparison are put together there, from frozen functions only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from ..client import REPO
from ..schemas import read_manifest

FOLDERS = ("bahi/extract", "bahi/verify", "baselines", "benchmarks")
FILES = ("bahi/normalise.py", "bahi/gstin.py", "bahi/schemas.py", "bahi/client.py", "bahi/pipeline.py",
         "bahi/eval/metrics.py", "bahi/eval/score.py", "bahi/eval/runner.py")
MANIFEST = "data/target/manifest.jsonl"
SECOND = "data/second/manifest.jsonl"        # its practice bills are not frozen
PHOTO = "data/photo/manifest.jsonl"          # the answers only: the photos are taken after the freeze
SKIPPED_PARTS = {"__pycache__", "data"}      # benchmarks/data is downloaded, not part of the repository


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_files(root: Path) -> list[str]:
    found = {f for f in (*FILES, MANIFEST, SECOND, PHOTO) if (root / f).exists()}
    for folder in FOLDERS:
        for p in (root / folder).rglob("*"):
            inside = p.relative_to(root / folder)
            hidden = SKIPPED_PARTS & set(inside.parts) or any(part[0] == "." for part in inside.parts)
            if p.is_file() and not hidden and p.suffix not in (".md", ".log"):
                found.add(p.relative_to(root).as_posix())
    if MANIFEST in found:
        found |= {f"data/target/{p}" for e in read_manifest(root / MANIFEST) for p in e.image_paths}
    if SECOND in found:
        found |= {f"data/second/{p}" for e in read_manifest(root / SECOND, "test2") for p in e.image_paths}
    return sorted(found)


def hashes(root: Path) -> dict[str, str]:
    return {f: _sha(root / f) for f in frozen_files(root)}


def status(root: Path = REPO) -> dict:
    """{"state": "missing" | "matches" | "changed", "commit": ..., "changed": [...], "refrozen": [...]}"""
    path = root / "results" / "FREEZE.json"
    if not path.exists():
        return {"state": "missing", "commit": None, "changed": [], "refrozen": []}
    freeze = json.loads(path.read_text(encoding="utf-8"))
    now = hashes(root)
    changed = sorted(f for f in freeze["files"].keys() | now.keys() if freeze["files"].get(f) != now.get(f))
    later = [*freeze["history"], freeze][1:]
    return {"state": "changed" if changed else "matches", "commit": freeze["commit"], "changed": changed,
            "refrozen": [{k: f[k] for k in ("reason", "after_test_data")} for f in later]}


def test_data_read(root: Path) -> bool:
    """Whether some system has already answered on the test split or a benchmark."""
    return any(p.name not in ("dev.run.json", "practice.run.json", "practice-first.run.json") for p in (root / "results" / "records").glob("*/*.run.json"))


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def freeze(root: Path = REPO, reason: str | None = None) -> dict:
    path = root / "results" / "FREEZE.json"
    history = []
    if path.exists():
        if not reason:
            raise SystemExit("Already frozen. Freezing again is recorded; say why with --reason.")
        old = json.loads(path.read_text(encoding="utf-8"))
        history = old["history"] + [{k: old[k] for k in ("commit", "frozen_at", "reason", "after_test_data")}]
    files = hashes(root)
    if MANIFEST not in files:
        raise SystemExit("There is no manifest to freeze yet.")
    dirty = _git(root, "status", "--porcelain", "--", *FOLDERS, *FILES, "data")
    if dirty:
        raise SystemExit(f"Commit these first, so that the commit describes what is frozen:\n{dirty}")
    record = {"commit": _git(root, "rev-parse", "HEAD"),
              "frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "reason": reason or "first freeze", "after_test_data": test_data_read(root), "history": history,
              "files": files}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reason", help="why the pipeline is being frozen again")
    done = freeze(reason=parser.parse_args().reason)
    print(f"Froze {len(done['files'])} files at commit {done['commit'][:12]} in results/FREEZE.json")
