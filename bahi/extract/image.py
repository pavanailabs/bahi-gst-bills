"""Prepare what the second and third read look at: a straight page, seen closer."""

from __future__ import annotations

import io
import math

import numpy as np
from PIL import Image, ImageFilter

MODEL_PIXELS = 24 * 266 * 266    # Patram looks at an image through at most 24 tiles, 266 px apart
MAX_TILT = 15                    # degrees; a page turned further is not a small slip of the hand
WORTH_TURNING = 1
CLEARLY_BETTER = 1.2             # how much sharper the rows must get before a page is turned


def slice_of(page: bytes, top: float, bottom: float) -> bytes:
    """A full-width slice of the page. Every image gets the same number of tiles at
    most, so a slice is seen larger than the whole page. A small scan is enlarged
    first, or the model would spend only a few tiles on it."""
    image = Image.open(io.BytesIO(page)).convert("RGB")
    crop = image.crop((0, int(image.height * top), image.width, int(image.height * bottom)))
    scale = math.sqrt(MODEL_PIXELS / (crop.width * crop.height))
    if scale > 1.2:
        crop = crop.resize((round(crop.width * scale), round(crop.height * scale)), Image.LANCZOS)
    return _png(crop)


def turned(page: bytes, degrees: int) -> bytes:
    """The page turned counter-clockwise by a multiple of 90 degrees, pixel for pixel."""
    return _png(Image.open(io.BytesIO(page)).convert("RGB").rotate(degrees, expand=True))


def straighten(page: bytes) -> bytes:
    """Turn a tilted page upright. On a tilted photo an amount stands level with the label
    of the next row, and Patram pairs the two. The first read keeps the page as it came."""
    image = Image.open(io.BytesIO(page)).convert("RGB")
    angle = tilt(image)
    if abs(angle) < WORTH_TURNING:
        return page
    paper = tuple(int(c) for c in np.median(np.asarray(image.resize((64, 64))), axis=(0, 1)))
    return _png(image.rotate(angle, Image.BICUBIC, expand=True, fillcolor=paper))


def tilt(image: Image.Image) -> float:
    """The turn, in degrees, that makes the lines of text level: ink then falls into full
    rows and empty rows, so the row totals change most sharply from one to the next."""
    small = image.convert("L")
    small.thumbnail((800, 800))
    around = np.asarray(small.filter(ImageFilter.BoxBlur(8)), dtype=np.float32)
    dark = around - np.asarray(small, dtype=np.float32) > 12       # darker than its surroundings: text, not shadow
    ink = Image.fromarray(dark.astype(np.uint8) * 255)
    if not dark.any():
        return 0.0

    def sharpness(angle: float) -> float:
        rows = np.asarray(ink.rotate(angle, Image.BILINEAR), dtype=np.float32).sum(axis=1)
        return float(np.square(np.diff(rows)).sum())

    rough = max(np.arange(-MAX_TILT, MAX_TILT + 1, 1.0), key=sharpness)
    best = float(max(np.arange(rough - 1, rough + 1.1, 0.25), key=sharpness))
    return best if abs(best) < MAX_TILT and sharpness(best) >= CLEARLY_BETTER * sharpness(0) else 0.0


def _png(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.save(buf, "PNG")
    return buf.getvalue()
