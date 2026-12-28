"""New bills for the second version of the reader, which searches every page of a bill.

    uv run --extra gen python -m data.gen.second

writes data/second: 24 two-page bills for practice, and the second test set of 120 bills, 40 of them with
two pages. The first test had only 6 of those, all with three rows before the totals. Here the
totals come after none to eight rows, or stand on page 1 with only the terms of sale behind them, and page 1 may
end with a sum carried over. The terms page is also put behind layouts that practice bills never have.
"""

import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

from playwright.sync_api import sync_playwright

from bahi.schemas import ManifestEntry

from . import bill as B
from .__main__ import CHROME_ARGS, make
from .plan import DEGRADATIONS, TWO_PAGE_LAYOUTS, Slot, _cycle, _look, _severity, compatible, schedule
from .printset import make_bill
from .render import Renderer

OUT = Path(__file__).resolve().parent.parent / "second"
SEEDS = {"practice": 20270102, "test2": 20270103}
ONE_PAGE = {"practice": 0, "test2": 80}
TWO_PAGE = {"practice": 24, "test2": 40}
TAILS = ((0,), (1, 2), (3, 4, 5), (6, 7, 8), None)       # rows on page 2; None: page 2 has only the terms
TERMS_LAYOUTS = {"practice": TWO_PAGE_LAYOUTS, "test2": ("einvoice", "composition", "billbook", *TWO_PAGE_LAYOUTS)}
PROBLEMS = ("total_mismatch", "gstin_check_digit", "injection", "wrong_tax_type", "blank_field", "supplier_gstin_missing")
WORKERS = 4


def two_page_slots(split: str) -> list[Slot]:
    seed, balance, problems, out = SEEDS[split], Counter(), 0, []
    for i in range(TWO_PAGE[split]):
        rng = random.Random(f"{seed}|{split}|two|{i}")
        tails = _cycle(TAILS, seed, split, "tail", i)
        layout = _cycle(TERMS_LAYOUTS[split] if tails is None else TWO_PAGE_LAYOUTS, seed, split, f"layout|{tails is None}",
                        i // len(TAILS) if tails is None else i)
        degradation = _cycle(DEGRADATIONS, seed, split, "degradation", i)
        severity = "none" if degradation == "clean" else _severity(layout, degradation, balance)
        case = "clean"
        if i % 4 == 3:                 # one in four has a problem, as in the first sets
            case = next(c for c in PROBLEMS[problems % len(PROBLEMS):] + PROBLEMS if compatible(c, layout))
            problems += 1
        slot = Slot(layout, degradation, case, 2, severity, tail=0 if tails is None else rng.choice(tails),
                    terms=tails is None, carried=tails is not None and rng.random() < 0.5)
        out.append(_look(seed, split, i, slot))
    return out


def slots(split: str) -> list[Slot]:
    one = [replace(s, pages=1) for s in schedule(SEEDS[split], "test", ONE_PAGE[split])]
    out = one + two_page_slots(split)
    random.Random(SEEDS[split]).shuffle(out)
    return out


def some(job: tuple[str, int]) -> list[tuple[int, str]]:
    split, k = job
    out = []
    with sync_playwright() as p:
        renderer = Renderer(p.chromium.launch(channel="chrome", args=CHROME_ARGS))
        for i, slot in list(enumerate(slots(split)))[k::WORKERS]:
            bill = make_bill(SEEDS[split], split, i, slot)
            if slot.case_type == "injection" and split == "test2":
                bill.extra["injection"] = B.TEST_INJECTIONS[i % len(B.TEST_INJECTIONS)]
            out.append((i, make(renderer, SEEDS[split], split, i, slot, OUT, bill).to_json()))
    return out


def main() -> None:
    lines = []
    for split in SEEDS:
        (OUT / split).mkdir(parents=True, exist_ok=True)
        with ProcessPoolExecutor(WORKERS) as pool:
            made = sorted(x for part in pool.map(some, [(split, k) for k in range(WORKERS)]) for x in part)
        lines += [text for _, text in made]
        kinds = [ManifestEntry.from_json(text) for _, text in made]
        print(split, len(kinds), "bills,", sum(len(e.image_paths) > 1 for e in kinds), "with two pages;", dict(Counter(e.case_type for e in kinds)))
    (OUT / "manifest.jsonl").write_text("".join(x + "\n" for x in lines), encoding="utf-8")


if __name__ == "__main__":
    main()
