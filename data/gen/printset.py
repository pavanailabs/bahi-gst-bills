"""Thirty bills to photograph with a phone, as a PDF to print or to show on a screen.

    uv run --extra gen python -m data.gen.printset --pdf bills-to-print.pdf

The bills are as synthetic as the others, but the camera and the light are real. The answers go to
data/photo/manifest.jsonl before any photo is taken. Nothing is tuned on this set. The photos in data/photo
were taken of a screen, not of paper: see docs/protocol.md.
"""

import argparse
import io
import random
from dataclasses import replace
from pathlib import Path

import pypdfium2 as pdfium
from playwright.sync_api import sync_playwright

from bahi.schemas import ManifestEntry

from . import bill as B
from .plan import CASES, HELD_OUT, Slot, compatible
from .render import Renderer, _check

SEED = 20270101
OUT = Path(__file__).resolve().parent.parent / "photo"
SPECIMEN = "Specimen for software testing"
# layout: how many bills
MIX = {"classic": 4, "software": 4, "thermal": 4, "service": 4, "composition": 4, "bilingual": 4, "einvoice": 3, "billbook": 3}
# One bill for each problem, on a layout where it can occur.
PROBLEMS = {"classic": "not_an_invoice", "software": "total_mismatch", "thermal": "injection", "service": "supplier_gstin_missing",
            "composition": "obscured_field", "bilingual": "wrong_tax_type", "einvoice": "gstin_check_digit", "billbook": "blank_field"}
TWO_PAGES = {"classic": dict(tail=0), "software": dict(tail=2), "service": dict(terms=True), "bilingual": dict(tail=6, carried=True)}


def slots() -> list[Slot]:
    assert sorted(PROBLEMS.values()) == sorted(CASES) and all(compatible(c, x) for x, c in PROBLEMS.items())
    out = []
    for layout, count in MIX.items():
        case = PROBLEMS[layout]
        out.append(Slot(layout, "phone", case, 1, variant="challan" if case == "not_an_invoice" else ""))
        if layout in TWO_PAGES:
            out.append(Slot(layout, "phone", "clean", 2, **TWO_PAGES[layout]))
        while sum(s.layout == layout for s in out) < count:
            dense = layout == "classic" and not any(s.dense for s in out)
            out.append(Slot(layout, "phone", "clean", 1, dense=dense))
    random.Random(SEED).shuffle(out)
    return out


def make_bill(seed: int, split: str, index: int, slot: Slot) -> B.Bill:
    """A bill whose second page has only terms must fit on one page, so it gets fewer rows."""
    bill = B.build(seed, split, index, replace(slot, pages=1) if slot.terms else slot)
    bill.slot = slot
    return bill


def sheets(renderer: Renderer, bill: B.Bill, code: str) -> list[bytes]:
    out, seen = [], []
    for page_no in range(1, bill.slot.pages + 1):
        html = renderer.html(bill, page_no, bill.slot.pages)
        assert html.count(SPECIMEN) == 1
        html = html.replace(SPECIMEN, f"{SPECIMEN} &middot; Print sheet {code}")
        css = ".foot { font-size: 11px !important; color: #444 !important; }"
        if bill.slot.layout == "thermal":
            css += ".page { margin: 24px auto; border: 1px dashed #aaa; }"
        if bill.obscured:       # as if ink was spilt on it
            css += f'[data-f="{bill.obscured}"] {{ background: #1b1b2b; color: #1b1b2b; padding: 3px 8px; border-radius: 7px; }}'
        html = html.replace("</style>", css + "</style>", 1)
        page = renderer.browser.new_page(viewport={"width": 794, "height": 1123})
        page.set_content(html)
        page.evaluate("() => document.fonts.ready")
        info = page.evaluate("""() => ({height: document.querySelector('.page').getBoundingClientRect().bottom,
            boxes: [...document.querySelectorAll('[data-f],[data-l]')].map(e => ({f: e.dataset.f || null, l: e.dataset.l || null, text: e.textContent}))})""")
        assert info["height"] <= 1124, (code, info["height"])
        seen += info["boxes"]
        page.emulate_media(media="screen")
        out.append(page.pdf(format="A4", print_background=True, page_ranges="1"))
        page.close()
    _check(bill, seen)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(prog="data.gen.printset")
    parser.add_argument("--pdf", type=Path, required=True)
    args = parser.parse_args()
    entries, book = [], pdfium.PdfDocument.new()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        renderer = Renderer(browser)
        for i, slot in enumerate(slots()):
            doc_id, bill = f"photo-{i + 1:02d}", make_bill(SEED, "photo", i, slot)
            if slot.case_type == "injection":
                bill.extra["injection"] = B.TEST_INJECTIONS[i % len(B.TEST_INJECTIONS)]
            suffixes = [""] if slot.pages == 1 else ["-p1", "-p2"]
            for sheet in sheets(renderer, bill, f"{i + 1:02d}"):
                one = pdfium.PdfDocument(io.BytesIO(sheet))
                assert len(one) == 1, doc_id
                book.import_pages(one)
            note = "; ".join(x for x in (bill.note, slot.variant, "small print" if slot.dense else "") if x)
            entries.append(ManifestEntry(doc_id, "photo", slot.layout, "phone", slot.case_type, [f"{doc_id}{s}.jpg" for s in suffixes],
                                         bill.truth(), bill.line_items(), bill.expected_reasons, bill.expected_flagged,
                                         held_out_layout=slot.layout in HELD_OUT, severity="none", seed=SEED, note=note))
        browser.close()
    args.pdf.parent.mkdir(parents=True, exist_ok=True)
    book.save(args.pdf)
    OUT.mkdir(exist_ok=True)
    (OUT / "manifest.jsonl").write_text("".join(e.to_json() + "\n" for e in entries), encoding="utf-8")
    print(f"{len(entries)} bills on {len(book)} sheets -> {args.pdf}")


if __name__ == "__main__":
    main()
