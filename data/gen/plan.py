"""Which layout, degradation and problem case each (split, index) gets.

The assignment for index i depends only on the indexes before it, so asking for
more bills never changes the earlier ones, and every prefix stays balanced.
"""

import random
from collections import Counter
from dataclasses import dataclass, replace

SEEN_LAYOUTS = ("classic", "software", "thermal", "service", "composition", "bilingual")
HELD_OUT = ("einvoice", "billbook")
DEGRADATIONS = ("clean", "photo", "photocopy", "blur", "lowres", "stamp")
CASES = ("total_mismatch", "gstin_check_digit", "supplier_gstin_missing", "wrong_tax_type",
         "blank_field", "not_an_invoice", "injection", "obscured_field")
TWO_PAGE_FROM = {"dev": (4, 12, 28), "test": (4, 8, 20, 36, 60, 88)}
TWO_PAGE_LAYOUTS = ("classic", "software", "service", "bilingual")


@dataclass(frozen=True)
class Slot:
    layout: str
    degradation: str
    case_type: str
    pages: int
    severity: str = "none"     # none for clean pages, else mild or hard
    variant: str = ""          # not_an_invoice only: challan or quotation
    print_style: str = "laser"  # laser, low_toner or dot_matrix
    dense: bool = False        # many lines in small print
    faded: bool = False        # faded thermal paper
    # Two-page bills only. The first two sets always have three rows before the totals on page 2.
    tail: int = 3              # rows on page 2
    carried: bool = False      # page 1 ends with the sum so far
    terms: bool = False        # the whole bill is on page 1, and page 2 has only the terms of sale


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


def _severity(layout: str, degradation: str, balance: Counter) -> str:
    """Mild or hard, from earlier slots only: even per degradation and layout, and never far from even overall."""
    def cost(sign: int) -> tuple:
        overall = abs(balance["all"] + sign)
        return (overall > 2, abs(balance[degradation] + sign) + abs(balance[layout] + sign), overall, -sign)

    sign = min((1, -1), key=cost)
    for key in ("all", degradation, layout):
        balance[key] += sign
    return "hard" if sign > 0 else "mild"


def _case(layout: str, degradation: str, severity: str, used: Counter, pairs: Counter) -> str:
    """The problem seen least with this layout and degradation, without letting any problem fall behind."""
    options = [c for c in CASES if compatible(c, layout)]
    floor = min(used[c] for c in CASES)
    return min(options, key=lambda c: (used[c] > floor + 1, pairs[c, layout] > 0, pairs[c, degradation] > 0,
                                       used[c], c not in ("not_an_invoice", "injection", "obscured_field"), pairs[c, severity], CASES.index(c)))


def _look(seed: int, split: str, i: int, slot: Slot) -> Slot:
    """How the bill is printed. Extra variety is kept off pages that are already hard to read."""
    rng = random.Random(f"{seed}|{split}|print|{i}")
    faded = slot.layout == "thermal" and slot.severity == "hard" and slot.degradation in ("photo", "photocopy", "stamp")
    print_style, dense = "laser", False
    if slot.severity != "hard" and slot.degradation in ("clean", "photo", "stamp") and slot.case_type != "obscured_field":
        draw = rng.random()
        if draw < 0.17:
            print_style = "low_toner"
        elif draw < 0.38 and slot.layout in ("classic", "thermal", "composition", "service"):
            print_style = "dot_matrix"
    if (slot.severity != "hard" and slot.degradation != "lowres" and slot.pages == 1 and print_style == "laser"
            and slot.layout in ("classic", "software", "bilingual")):
        dense = rng.random() < 0.45
    return replace(slot, faded=faded, print_style=print_style, dense=dense)


def schedule(seed: int, split: str, count: int) -> list[Slot]:
    layouts = SEEN_LAYOUTS + HELD_OUT if split == "test" else SEEN_LAYOUTS
    used, pairs, balance = Counter(), Counter(), Counter()
    waiting = list(TWO_PAGE_FROM[split])
    slots = []
    for i in range(count):
        layout = _cycle(layouts, seed, split, "layout", i)
        degradation = _cycle(DEGRADATIONS, seed, split, "degradation", i)
        severity = "none" if degradation == "clean" else _severity(layout, degradation, balance)
        case, variant = "clean", ""
        # one problem bill in every block of four
        if i % 4 == random.Random(f"{seed}|{split}|problem|{i // 4}").randrange(4):
            case = _case(layout, degradation, severity, used, pairs)
            if case == "not_an_invoice":
                variant = ("quotation", "challan")[used[case] % 2]
            used[case] += 1
            for key in (layout, degradation, severity):
                pairs[case, key] += 1
        pages = 1
        if waiting and i >= waiting[0] and case == "clean" and layout in TWO_PAGE_LAYOUTS:
            waiting.pop(0)
            pages = 2
        slot = Slot(layout, degradation, case, pages, severity, variant)
        slots.append(_look(seed, split, i, slot))
    return slots
