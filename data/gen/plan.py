"""Which layout, degradation and problem case each (split, index) gets.

The assignment for index i depends only on the indexes before it, so asking for
more bills never changes the earlier ones, and every prefix stays balanced.
"""

import random
from dataclasses import dataclass

SEEN_LAYOUTS = ("classic", "software", "thermal", "service", "composition", "bilingual")
HELD_OUT = ("einvoice", "billbook")
DEGRADATIONS = ("clean", "photo", "photocopy", "blur", "lowres", "stamp")
CASES = ("total_mismatch", "gstin_check_digit", "supplier_gstin_missing", "wrong_tax_type",
         "blank_field", "not_an_invoice", "injection", "obscured_field")
TWO_PAGE_FROM = {"dev": (4, 12), "test": (4, 8, 20, 36)}
TWO_PAGE_LAYOUTS = ("classic", "software", "service", "bilingual")


@dataclass(frozen=True)
class Slot:
    layout: str
    degradation: str
    case_type: str
    pages: int


def compatible(case: str, layout: str) -> bool:
    if case == "supplier_gstin_missing":
        return layout not in ("einvoice", "composition")
    if case == "wrong_tax_type":
        return layout != "composition"
    if case == "not_an_invoice":
        return layout in ("classic", "software", "thermal", "bilingual", "service")
    return True


def _cycle(values: tuple, seed: int, split: str, kind: str, index: int):
    """Shuffled blocks, so each run of len(values) holds every value once."""
    block, pos = divmod(index, len(values))
    order = list(values)
    random.Random(f"{seed}|{split}|{kind}|{block}").shuffle(order)
    return order[pos]


def schedule(seed: int, split: str, count: int) -> list[Slot]:
    layouts = SEEN_LAYOUTS + HELD_OUT if split == "test" else SEEN_LAYOUTS
    used = dict.fromkeys(CASES, 0)
    waiting = list(TWO_PAGE_FROM[split])
    slots = []
    for i in range(count):
        layout = _cycle(layouts, seed, split, "layout", i)
        case = "clean"
        # one problem bill in every block of four
        if i % 4 == random.Random(f"{seed}|{split}|problem|{i // 4}").randrange(4):
            case = min((c for c in CASES if compatible(c, layout)), key=lambda c: (used[c], CASES.index(c)))
            used[case] += 1
        pages = 1
        if waiting and i >= waiting[0] and case == "clean" and layout in TWO_PAGE_LAYOUTS:
            waiting.pop(0)
            pages = 2
        slots.append(Slot(layout, _cycle(DEGRADATIONS, seed, split, "degradation", i), case, pages))
    return slots
