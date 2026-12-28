"""Turn a Bill into page images with Chrome, and check the page shows exactly the recorded truth."""

import base64
import io
from pathlib import Path

import qrcode
from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup
from PIL import Image

from .bill import Bill, _tax_paise, grouped

HERE = Path(__file__).parent
FONTS = (("Noto Sans", "NotoSans.ttf"), ("Noto Deva", "NotoSansDevanagari.ttf"),
         ("Noto Mono", "NotoSansMono.ttf"), ("Patrick Hand", "PatrickHand-Regular.ttf"))
LONG_SIDE = 2000
FOOT = '<div class="foot">'

MEASURE = """() => {
  const boxes = [...document.querySelectorAll('[data-f],[data-l],[data-x]')].map(e => {
    const r = e.getBoundingClientRect();
    return {f: e.dataset.f || null, l: e.dataset.l || null, x: e.dataset.x || null, text: e.textContent,
            box: [r.left, r.top, r.right, r.bottom]};
  });
  const p = document.querySelector('.page').getBoundingClientRect();
  return {boxes, width: document.documentElement.scrollWidth, height: p.height};
}"""


def _font_css() -> str:
    faces = []
    for family, name in FONTS:
        data = base64.b64encode((HERE / "fonts" / name).read_bytes()).decode()
        faces.append(f"@font-face {{ font-family: '{family}'; font-weight: 100 900; "
                     f"src: url(data:font/ttf;base64,{data}); }}")
    return "\n".join(faces)


def _qr() -> str:
    buf = io.BytesIO()
    qrcode.make("SPECIMEN", box_size=6, border=2).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


class Renderer:
    def __init__(self, browser):
        self.browser = browser
        self.env = Environment(loader=FileSystemLoader([HERE / "templates", HERE / "templates" / "held_out"]),
                               autoescape=True)
        self.fonts = Markup(_font_css())
        self.qr = _qr()

    def html(self, bill: Bill, page_no: int, pages: int) -> str:
        def f(name):
            text = bill.raw.get(name)
            if text is not None:
                return Markup('<span data-f="{}">{}</span>').format(name, text)
            # marks where a blank field would be, so that nothing is later drawn there
            blank = bill.slot.case_type == "blank_field" and name in bill.expected_flagged
            return Markup('<span data-x="blank"></span>') if blank else ""

        def cell(i, key):
            text = bill.lines[i].get(key)
            return Markup('<span data-l="{}.{}">{}</span>').format(i, key, text) if text is not None else ""

        rows = list(enumerate(bill.lines))
        slot = bill.slot
        last = page_no == pages
        if pages == 2 and slot.terms:
            last = page_no == 1
        elif pages == 2:
            split = len(rows) - slot.tail
            rows = rows[:split] if page_no == 1 else rows[split:]
        summary = [r | {"half": f"{r['rate'] / 2:g}"} for r in bill.summary]
        name = "terms" if slot.terms and page_no == 2 else slot.layout
        html = self.env.get_template(f"{name}.html").render(
            f=f, cell=cell, raw=bill.raw, x=bill.extra, s=bill.style, rows=rows, summary=summary,
            page_no=page_no, pages=pages, last=last, fonts=self.fonts,
            round_label="Round Off", qr=self.qr, dense=bill.slot.dense,
            dot=bill.slot.print_style == "dot_matrix")
        if slot.carried and not last:
            so_far = grouped(sum(_tax_paise(row["taxable_amount"]) for _, row in rows), bill.style["group"])
            assert html.count(FOOT) == 1, slot.layout
            html = html.replace(FOOT, f'<div style="text-align:right">Carried over to next page: <b>{so_far}</b></div>{FOOT}')
        return html

    def render(self, bill: Bill) -> list[tuple[Image.Image, list[dict]]]:
        """One (image, boxes) per page; boxes are in image pixels."""
        out, seen = [], []
        width = 420 if bill.slot.layout == "thermal" else 794
        for page_no in range(1, bill.slot.pages + 1):
            html = self.html(bill, page_no, bill.slot.pages)
            height = self._shoot(html, width, 1.0)[1]["height"]
            scale = min(LONG_SIDE / max(height, width), 3.0)
            png, info = self._shoot(html, width, scale)
            assert info["width"] <= width, f"{bill.slot.layout}: page is wider than {width}"
            assert width != 794 or info["height"] <= 1124, f"{bill.slot.layout}: page overflows ({info['height']})"
            boxes = [b | {"box": [v * scale for v in b["box"]]} for b in info["boxes"]]
            seen += boxes
            out.append((Image.open(io.BytesIO(png)).convert("RGB"), boxes))
        _check(bill, seen)
        return out

    def _shoot(self, html: str, width: int, scale: float):
        context = self.browser.new_context(viewport={"width": width, "height": 600}, device_scale_factor=scale)
        page = context.new_page()
        page.set_content(html)
        page.evaluate("() => document.fonts.ready")
        info = page.evaluate(MEASURE)
        png = page.screenshot(full_page=True)
        context.close()
        return png, info


def _check(bill: Bill, boxes: list[dict]) -> None:
    """Every recorded string is on the page, and nothing tagged as a field says anything else."""
    fields = {(b["f"], b["text"]) for b in boxes if b["f"]}
    assert fields == set(bill.raw.items()), (bill.slot, fields ^ set(bill.raw.items()))
    cells = {(b["l"], b["text"]) for b in boxes if b["l"]}
    shown = {"description", "hsn", "quantity", "unit", "rate", "taxable_amount", "gst_rate"}
    wanted = {(f"{i}.{k}", v) for i, row in enumerate(bill.lines) for k, v in row.items() if k in shown and v}
    assert wanted <= cells, (bill.slot, wanted - cells)
