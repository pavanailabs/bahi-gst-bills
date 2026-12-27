"""Paths, checksummed download and fixed-seed sampling shared by the adapters."""

from __future__ import annotations

import hashlib
import json
import random
import urllib.request
from pathlib import Path

from .base import BenchDoc

ROOT = Path(__file__).parent
DATA = ROOT / "data"          # git-ignored: images are never redistributed
LABELS = ROOT / "labels"      # committed: our mapping of the test-split labels, no images


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(url: str, path: Path, checksum: str) -> None:
    """Download url to path unless a file with the right checksum is already there."""
    if path.exists() and sha256(path) == checksum:
        print(f"{path.name}: present, checksum ok")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    print(f"downloading {url}")
    request = urllib.request.Request(url, headers={"User-Agent": "bahi-benchmarks"})
    with urllib.request.urlopen(request, timeout=120) as response, open(part, "wb") as out:
        while chunk := response.read(1 << 20):
            out.write(chunk)
    found = sha256(part)
    if found != checksum:
        raise RuntimeError(f"{path.name}: sha256 is {found}, expected {checksum}")
    part.replace(path)
    print(f"{path.name}: downloaded, checksum ok")


def write_labels(name: str, attribution: str, rows: list[dict]) -> None:
    LABELS.mkdir(exist_ok=True)
    lines = [{"_attribution": attribution}, *sorted(rows, key=lambda r: r["doc_id"])]
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in lines)
    (LABELS / f"{name}.jsonl").write_text(text, encoding="utf-8")


def sample(name: str, n: int, seed: int) -> list[BenchDoc]:
    """Seeded shuffle of the whole test split, first n. A smaller n is a prefix of a larger one,
    so model calls already cached for it are reused. Images are filled in by the adapter."""
    with open(LABELS / f"{name}.jsonl", encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh][1:]
    if not 0 <= n <= len(rows):
        raise ValueError(f"{name}: the test split has {len(rows)} documents, asked for {n}")
    random.Random(seed).shuffle(rows)
    return [BenchDoc(r["doc_id"], [], r["truth"], r.get("lines", [])) for r in rows[:n]]
