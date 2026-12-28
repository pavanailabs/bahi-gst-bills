"""One bill in, one result record out. The evaluation and the app both call this,
so what we measure is what the user runs."""

from __future__ import annotations

import io
from dataclasses import replace
from datetime import date
from pathlib import Path

from .schemas import FIELD_NAMES, BillResult, Extraction, FieldResult, LineItem, State, Status

IPHONE_SUFFIXES = {".heic", ".heif"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"} | IPHONE_SUFFIXES
MAX_PAGES = 3


def load_pages(path: str | Path, dpi: int = 200) -> list[bytes]:
    """Read an image or a PDF into upright page images. PNG and JPEG files that are
    already upright pass through untouched, so evaluation bytes never change."""
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        import pypdfium2

        pdf = pypdfium2.PdfDocument(path)
        if len(pdf) > MAX_PAGES:
            raise ValueError(f"{path.name} has {len(pdf)} pages; the limit is {MAX_PAGES}")
        return [_png(page.render(scale=dpi / 72).to_pil()) for page in pdf]
    if path.suffix.lower() not in IMAGE_SUFFIXES:
        raise ValueError(f"{path.name} is not an image or a PDF")
    from PIL import Image, ImageOps, ImageSequence

    if path.suffix.lower() in IPHONE_SUFFIXES:
        from pillow_heif import register_heif_opener

        register_heif_opener()
    data = path.read_bytes()
    image = Image.open(io.BytesIO(data))
    if image.format in ("PNG", "JPEG") and image.getexif().get(0x0112, 1) == 1:
        return [data]
    frames = getattr(image, "n_frames", 1)
    if frames > MAX_PAGES:
        raise ValueError(f"{path.name} has {frames} pages; the limit is {MAX_PAGES}")
    return [_png(ImageOps.exif_transpose(f)) for f in ImageSequence.Iterator(image)]   # phones store photos sideways


def _png(image) -> bytes:
    buf = io.BytesIO()
    image.convert("RGB").save(buf, "PNG")
    return buf.getvalue()


def run_bill(client, doc_id: str, corpus: str, images: list[bytes], *, fields=FIELD_NAMES, lines: bool = True,
             policy=None, as_of: date | None = None, every_page: bool = True) -> tuple[BillResult, Extraction]:
    """Read a bill with Patram and decide what can be trusted."""
    from .extract import extract_bill
    from .verify import decide

    extraction = extract_bill(client, doc_id, corpus, images, fields=fields, lines=lines, every_page=every_page)
    return decide(extraction, policy=policy, as_of=as_of), extraction


def one_pass(extraction: Extraction, pass_id: str = "p1") -> Extraction:
    """What the reader would have known after a single pass: that pass's answers and calls
    only. Page-level notices come from a later question, so they are dropped too."""
    def mine(tag: str) -> bool:
        return tag.split(".")[0] == pass_id

    return replace(extraction, notices=[],
                   readings={f: [r for r in rs if mine(r.pass_id)] for f, rs in extraction.readings.items()},
                   lines=[x for x in extraction.lines if mine(x.pass_id)],
                   errors=[e for e in extraction.errors if mine(e.split(":")[0])],
                   calls=[c for c in extraction.calls if mine(c.pass_id)])


def accept_everything(extraction: Extraction, system: str, pass_id: str = "p1") -> BillResult:
    """Baseline: take one pass at its word, with no checks and no review. Where the
    model itself says it cannot read a value, or wrote something that is no value of
    that kind, there is nothing to accept: that is an abstention, not an answer."""
    fields = {}
    for name, readings in extraction.readings.items():
        r = next((r for r in readings if r.pass_id == pass_id), None)
        value = r.value if r and r.state == State.PRESENT else None
        nothing = r is not None and (r.state == State.UNREADABLE or (r.state == State.PRESENT and value is None))
        status = Status.ABSTAIN if nothing else Status.ACCEPT
        fields[name] = FieldResult(value, status, [], r.confidence or 0.0 if r else 0.0, r.raw if r else None)
    items: list[LineItem] = next((x.items for x in extraction.lines if x.pass_id == pass_id), [])
    seconds = sum(c.latency_s for c in extraction.calls if c.pass_id.split(".")[0] == pass_id)
    return BillResult(extraction.doc_id, extraction.corpus, system, extraction.model_id, fields, items,
                      Status.ACCEPT, [], Status.ACCEPT, [], round(seconds, 3), list(extraction.errors))
