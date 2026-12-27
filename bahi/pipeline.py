"""One bill in, one result record out. The evaluation and the app both call this,
so what we measure is what the user runs."""

from __future__ import annotations

import io
from datetime import date
from pathlib import Path

from .schemas import FIELD_NAMES, BillResult, Extraction, FieldResult, LineItem, State, Status

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
MAX_PAGES = 3


def load_pages(path: str | Path, dpi: int = 200) -> list[bytes]:
    """Read an image or a PDF into page images. PNG and JPEG files pass through untouched."""
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        import pypdfium2

        pdf = pypdfium2.PdfDocument(path)
        if len(pdf) > MAX_PAGES:
            raise ValueError(f"{path.name} has {len(pdf)} pages; the limit is {MAX_PAGES}")
        return [_png(page.render(scale=dpi / 72).to_pil()) for page in pdf]
    if path.suffix.lower() not in IMAGE_SUFFIXES:
        raise ValueError(f"{path.name} is not an image or a PDF")
    data = path.read_bytes()
    if data[:4] == b"\x89PNG" or data[:2] == b"\xff\xd8":
        return [data]
    from PIL import Image

    return [_png(Image.open(io.BytesIO(data)))]


def _png(image) -> bytes:
    buf = io.BytesIO()
    image.convert("RGB").save(buf, "PNG")
    return buf.getvalue()


def run_bill(client, doc_id: str, corpus: str, images: list[bytes], *, fields=FIELD_NAMES, lines: bool = True,
             policy=None, as_of: date | None = None) -> tuple[BillResult, Extraction]:
    """Read a bill with Patram and decide what can be trusted."""
    from .extract import extract_bill
    from .verify import decide

    extraction = extract_bill(client, doc_id, corpus, images, fields=fields, lines=lines)
    return decide(extraction, policy=policy, as_of=as_of), extraction


def accept_everything(extraction: Extraction, system: str, pass_id: str = "p1") -> BillResult:
    """Baseline: take one pass at its word, with no checks and no review."""
    fields = {}
    for name, readings in extraction.readings.items():
        r = next((r for r in readings if r.pass_id == pass_id), None)
        value = r.value if r and r.state == State.PRESENT else None
        fields[name] = FieldResult(value, Status.ACCEPT, [], r.confidence or 0.0 if r else 0.0, r.raw if r else None)
    items: list[LineItem] = next((x.items for x in extraction.lines if x.pass_id == pass_id), [])
    seconds = sum(c.latency_s for c in extraction.calls if c.pass_id.split(".")[0] == pass_id)
    return BillResult(extraction.doc_id, extraction.corpus, system, extraction.model_id, fields, items,
                      Status.ACCEPT, [], Status.ACCEPT, [], round(seconds, 3), list(extraction.errors))
