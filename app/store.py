"""A batch is a folder of plain files, so that nothing is lost on a crash.

batch.json       name and bill list, written once at upload
files/           the uploaded bills, renamed 0001.pdf, 0002.jpg, ... (0003.jpg, 0003-2.jpg: two photos of one bill)
pages/           page images, as the model saw them
results.jsonl    one BillResult per bill read; the last line for a bill wins
readings.jsonl   what each pass read, to show two readings that differ
decisions.jsonl  what the reviewer decided, appended one event at a time

Uploaded names are kept only as text to display. No path is built from them.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import threading
from datetime import datetime
from pathlib import Path

from bahi.pipeline import IMAGE_SUFFIXES, MAX_PAGES
from bahi.schemas import BillResult

ACCEPTED_SUFFIXES = IMAGE_SUFFIXES | {".pdf"}
_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,60}")
_PAGE = re.compile(r"(.*[^ _-])[ _-]p([1-9])", re.IGNORECASE)    # "sharma-p2". Not "page 2": scanners name whole stacks so
_LOCK = threading.RLock()


def _display_name(filename: str) -> str:
    base = filename.replace("\\", "/").rsplit("/", 1)[-1]
    return "".join(c for c in base if c.isprintable())[:120] or "unnamed"


def _one_bill_each(files: list[tuple[str, str, bytes]]) -> list[list[tuple[str, str, bytes]]]:
    """Photos named as pages 1, 2, ... of the same bill belong together. Nothing is guessed from
    anything but the name, and a set with a missing or repeated page, or too many, stays as separate bills."""
    pages: dict[str, dict[int, tuple[str, str, bytes]]] = {}
    named = [_PAGE.fullmatch(Path(shown).stem) if suffix != ".pdf" else None for shown, suffix, _ in files]
    keys = [m[1].casefold() if m else "" for m in named]
    for m, key, file in zip(named, keys, files):
        if m:
            pages.setdefault(key, {})[int(m[2])] = file
    whole = {k for k, found in pages.items()
             if 1 < len(found) <= MAX_PAGES and sorted(found) == list(range(1, keys.count(k) + 1))}
    out, done = [], set()
    for key, file in zip(keys, files):
        if key not in whole:
            out.append([file])
        elif key not in done:
            done.add(key)
            out.append([pages[key][n] for n in sorted(pages[key])])
    return out


def _read_lines(path: Path) -> list[dict]:
    if not path.exists():
        return []
    records = []
    for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
        try:
            records.append(json.loads(line))
        except ValueError:
            continue    # blank, or torn by a crash in the middle of a write
    return records


def _append_line(path: Path, text: str) -> None:
    with _LOCK, open(path, "a+b") as fh:
        if fh.tell():
            fh.seek(-1, os.SEEK_END)
            if fh.read(1) != b"\n":
                fh.write(b"\n")
        fh.write(text.encode() + b"\n")
        fh.flush()
        os.fsync(fh.fileno())


class Batch:
    def __init__(self, folder: Path | str):
        self.folder = Path(folder)
        self.id = self.folder.name
        self.meta = json.loads((self.folder / "batch.json").read_text(encoding="utf-8"))

    @property
    def name(self) -> str:
        return self.meta["name"]

    @property
    def bills(self) -> list[dict]:
        return self.meta["bills"]

    def bill(self, bill_id: str) -> dict | None:
        return next((b for b in self.bills if b["id"] == bill_id), None)

    @classmethod
    def create(cls, folder: Path, name: str, files: list[tuple[str, bytes]]) -> tuple[Batch, list[str]]:
        """Copy the bills in. Returns the batch and the names of files that were not bills."""
        good, skipped = [], []
        for filename, data in files:
            shown = _display_name(filename)
            suffix = Path(shown).suffix.lower()
            if suffix in ACCEPTED_SUFFIXES and data and not shown.startswith("."):
                good.append((shown, suffix, data))
            else:
                skipped.append(shown)
        if not good:
            raise ValueError("None of these files is an image or a PDF.")
        (folder / "files").mkdir(parents=True)
        (folder / "pages").mkdir()
        bills = []
        for number, parts in enumerate(_one_bill_each(good), 1):
            bill_id = f"{number:04d}"
            sources = []
            for page, (_, suffix, data) in enumerate(parts, 1):
                sources.append(f"files/{bill_id}{f'-{page}' if page > 1 else ''}{suffix}")
                (folder / sources[-1]).write_bytes(data)
            shown = parts[0][0] + (f" and {len(parts) - 1} more" if len(parts) > 1 else "")
            bills.append({"id": bill_id, "filename": shown, "source": sources[0], "more_pages": sources[1:]})
        meta = {"name": name, "created": datetime.now().isoformat(timespec="seconds"), "bills": bills}
        # Written last and in one step: a folder with batch.json is a complete batch.
        (folder / "batch.tmp").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        os.replace(folder / "batch.tmp", folder / "batch.json")
        return cls(folder), skipped

    # --- pages ---------------------------------------------------------------

    def save_pages(self, bill_id: str, images: list[bytes]) -> None:
        for old in self.pages(bill_id):
            old.unlink()
        for number, data in enumerate(images, 1):
            suffix = "png" if data[:4] == b"\x89PNG" else "jpg"
            (self.folder / "pages" / f"{bill_id}-{number}.{suffix}").write_bytes(data)

    def pages(self, bill_id: str) -> list[Path]:
        return sorted((self.folder / "pages").glob(f"{bill_id}-*"))

    def source(self, bill: dict) -> Path:
        return self.folder / bill["source"]

    def sources(self, bill: dict) -> list[Path]:
        """More than one when a bill came as several photos."""
        return [self.source(bill)] + [self.folder / s for s in bill.get("more_pages", [])]

    # --- results and decisions -----------------------------------------------

    def add_result(self, result: BillResult, readings: dict) -> None:
        line = json.dumps({"bill": result.doc_id, "readings": readings}, ensure_ascii=False)
        _append_line(self.folder / "readings.jsonl", line)
        _append_line(self.folder / "results.jsonl", result.to_json())

    def results(self) -> dict[str, BillResult]:
        found = {}
        for record in _read_lines(self.folder / "results.jsonl"):
            result = BillResult.from_json(json.dumps(record))
            found[result.doc_id] = result
        return found

    def readings(self) -> dict[str, dict]:
        return {r["bill"]: r["readings"] for r in _read_lines(self.folder / "readings.jsonl")}

    def add_decision(self, event: dict) -> None:
        stamped = event | {"at": datetime.now().isoformat(timespec="seconds")}
        _append_line(self.folder / "decisions.jsonl", json.dumps(stamped, ensure_ascii=False))

    def decisions(self) -> dict[str, dict[str, dict]]:
        """bill id -> target -> the latest decision still standing."""
        standing: dict[str, dict[str, dict]] = {}
        for event in _read_lines(self.folder / "decisions.jsonl"):
            of_bill = standing.setdefault(event["bill"], {})
            of_bill.pop(event["target"], None)
            if event["action"] != "undo":
                of_bill[event["target"]] = event
        return standing


class Library:
    """All the batches under one folder."""

    def __init__(self, root: Path | str):
        self.root = Path(root).expanduser()

    def create(self, name: str, files: list[tuple[str, bytes]]) -> tuple[Batch, list[str]]:
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "batch"
        folder = self.root / f"{slug}-{secrets.token_hex(3)}"
        try:
            return Batch.create(folder, name, files)
        except ValueError:
            shutil.rmtree(folder, ignore_errors=True)
            raise

    def get(self, batch_id: str) -> Batch | None:
        if not _ID.fullmatch(batch_id) or not (self.root / batch_id / "batch.json").is_file():
            return None
        return Batch(self.root / batch_id)

    def all(self) -> list[Batch]:
        if not self.root.is_dir():
            return []
        batches = [b for p in self.root.iterdir() if (b := self.get(p.name))]
        return sorted(batches, key=lambda b: b.meta["created"], reverse=True)
