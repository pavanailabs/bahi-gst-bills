"""uv run python -m data.gen --dev 60 --test 120 --seed 20261228"""

import argparse
import hashlib
import random
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright

from bahi.schemas import ManifestEntry

from . import bill as B
from .degrade import degrade, encode, obscure, print_look
from .plan import HELD_OUT, Slot, schedule
from .render import Renderer

# Without these, the same page can come out a shade different from one run to the next.
CHROME_ARGS = ["--disable-gpu", "--disable-partial-raster", "--disable-skia-runtime-opts", "--num-raster-threads=1"]
TARGET = Path(__file__).resolve().parent.parent / "target"


def make(renderer: Renderer, seed: int, split: str, index: int, slot: Slot, out: Path, bill: B.Bill | None = None) -> ManifestEntry:
    doc_id = f"{split}-{index:03d}"
    bill = bill or B.build(seed, split, index, slot)
    paths = []
    for page_no, (image, boxes) in enumerate(renderer.render(bill), 1):
        digest = hashlib.sha256(f"{seed}|{split}|{index}|{page_no}".encode()).digest()
        rng = random.Random(digest)
        gen = np.random.default_rng(int.from_bytes(digest[:8], "big"))
        if bill.obscured:
            image = obscure(image, boxes, bill.obscured, rng)
        image = print_look(image, boxes, slot, rng, gen)
        data, ext = encode(degrade(image, boxes, slot, rng, gen), slot)
        path = f"{split}/{doc_id}{f'-p{page_no}' if slot.pages > 1 else ''}.{ext}"
        (out / path).write_bytes(data)
        paths.append(path)
    looks = [slot.variant, slot.print_style.replace("_", " ") if slot.print_style != "laser" else "",
             "small print" if slot.dense else "", "faded thermal print" if slot.faded else ""]
    return ManifestEntry(doc_id, split, slot.layout, slot.degradation, slot.case_type, paths, bill.truth(),
                         bill.line_items(), bill.expected_reasons, bill.expected_flagged,
                         held_out_layout=slot.layout in HELD_OUT, severity=slot.severity, seed=seed,
                         note="; ".join(x for x in [bill.note, *looks] if x))


def main() -> None:
    parser = argparse.ArgumentParser(prog="data.gen")
    parser.add_argument("--dev", type=int, default=60)
    parser.add_argument("--test", type=int, default=120)
    parser.add_argument("--seed", type=int, default=20261228)
    parser.add_argument("--out", type=Path, default=TARGET)
    args = parser.parse_args()
    entries = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", args=CHROME_ARGS)
        renderer = Renderer(browser)
        for split, count in (("dev", args.dev), ("test", args.test)):
            (args.out / split).mkdir(parents=True, exist_ok=True)
            for index, slot in enumerate(schedule(args.seed, split, count)):
                entries.append(make(renderer, args.seed, split, index, slot, args.out))
                print(entries[-1].doc_id, slot.layout, slot.degradation, slot.severity, slot.case_type, flush=True)
        browser.close()
    used = {p for e in entries for p in e.image_paths}
    for split in ("dev", "test"):
        for stale in (args.out / split).iterdir():
            if f"{split}/{stale.name}" not in used:
                stale.unlink()
    tmp = args.out / "manifest.tmp"
    tmp.write_text("".join(e.to_json() + "\n" for e in entries), encoding="utf-8")
    tmp.replace(args.out / "manifest.jsonl")
    print(f"{len(entries)} bills -> {args.out}")


if __name__ == "__main__":
    main()
