"""Make a clean render look like what reaches a bookkeeper."""

import io
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .render import HERE


def obscure(image: Image.Image, boxes: list[dict], name: str, rng: random.Random) -> Image.Image:
    """Ink blot over every place the field is printed."""
    out = image.copy()
    draw = ImageDraw.Draw(out)
    ink = rng.choice([(22, 24, 60), (25, 20, 18), (60, 18, 20)])
    for b in boxes:
        if b["f"] != name:
            continue
        x0, y0, x1, y1 = b["box"]
        h = y1 - y0
        # solid core first, so no character survives, then ragged edges
        draw.rounded_rectangle([x0 - 4, y0 - 2, x1 + 4, y1 + 2], radius=h / 2, fill=ink)
        for _ in range(40):
            cx, cy = rng.uniform(x0, x1), rng.choice([y0, y1]) + rng.uniform(-3, 3)
            r = rng.uniform(h * 0.1, h * 0.35)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
    return out


def _free_spot(size, boxes, w, h, rng):
    """A w x h spot that touches no field or line value."""
    width, height = size
    for _ in range(600):
        x, y = rng.uniform(10, max(11, width - w - 10)), rng.uniform(height * 0.05, max(11, height - h - 10))
        if all(x + w < b["box"][0] or x > b["box"][2] or y + h < b["box"][1] or y > b["box"][3] for b in boxes):
            return int(x), int(y)
    return None


def stamp(image: Image.Image, boxes: list[dict], rng: random.Random) -> Image.Image:
    """A rubber stamp clear of the values, plus pen marks beside them."""
    out = image.convert("RGBA")
    unit = max(image.size) / 2000
    font = ImageFont.truetype(str(HERE / "fonts" / "NotoSans.ttf"), int(40 * unit))
    word = rng.choice(["RECEIVED", "PAID", "CHECKED", "ENTERED"])
    colour = rng.choice([(40, 60, 170, 170), (170, 30, 40, 170), (90, 40, 130, 170)])
    w, h = int(300 * unit), int(130 * unit)
    tile = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(tile)
    d.ellipse([4, 4, w - 4, h - 4], outline=colour, width=max(2, int(5 * unit)))
    d.text((w / 2, h / 2), word, font=font, fill=colour, anchor="mm")
    tile = tile.rotate(rng.uniform(-18, 18), expand=True, resample=Image.BICUBIC)
    spot = _free_spot(out.size, boxes, tile.width, tile.height, rng)
    if spot:
        out.alpha_composite(tile, spot)
    d = ImageDraw.Draw(out)
    pen = (25, 40, 150, 220)
    for b in rng.sample(boxes, min(6, len(boxes))):
        x, y = b["box"][2] + 8 * unit, b["box"][3]
        tick = [x, y - 10 * unit, x + 8 * unit, y, x + 26 * unit, y - 24 * unit]
        clear = all(tick[4] < o["box"][0] or x > o["box"][2] or y < o["box"][1] or tick[5] > o["box"][3]
                    for o in boxes)
        if clear and tick[4] < out.width:
            d.line(tick, fill=pen, width=max(2, int(3 * unit)))
    return out.convert("RGB")


def _noise(a, gen, sigma):
    return np.clip(a.astype(np.float32) + gen.normal(0, sigma, a.shape), 0, 255).astype(np.uint8)


def photo(image: Image.Image, rng: random.Random, gen) -> Image.Image:
    page = np.array(image)
    h, w = page.shape[:2]
    margin = int(0.06 * max(w, h))
    W, H = w + 2 * margin, h + 2 * margin
    desk = np.array(rng.choice([(96, 72, 52), (70, 72, 78), (140, 118, 92), (48, 60, 50)]), np.float32)
    grain = cv2.GaussianBlur(gen.normal(0, 28, (H, W)).astype(np.float32), (0, 0), 3)
    back = np.clip(desk + grain[..., None], 0, 255).astype(np.uint8)
    j = margin * 0.65
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[x + margin + rng.uniform(-j, j), y + margin + rng.uniform(-j, j)] for x, y in src])
    matrix = cv2.getPerspectiveTransform(src, dst)
    warped = cv2.warpPerspective(page, matrix, (W, H), flags=cv2.INTER_LINEAR)
    mask = cv2.warpPerspective(np.full((h, w), 255, np.uint8), matrix, (W, H))[..., None] / 255.0
    out = warped * mask + back * (1 - mask)
    angle = rng.uniform(0, 2 * np.pi)
    yy, xx = np.mgrid[0:H, 0:W]
    ramp = (xx / W - 0.5) * np.cos(angle) + (yy / H - 0.5) * np.sin(angle)
    out = out * (0.86 + 0.26 * ramp)[..., None] * np.array([1.0, 0.98, 0.94])
    out = cv2.GaussianBlur(np.clip(out, 0, 255).astype(np.uint8), (0, 0), 0.6)
    return Image.fromarray(_noise(out, gen, 3))


def photocopy(image: Image.Image, rng: random.Random, gen) -> Image.Image:
    grey = np.array(image.convert("L"))
    h, w = grey.shape
    matrix = cv2.getRotationMatrix2D((w / 2, h / 2), rng.choice([-1, 1]) * rng.uniform(0.5, 1.8), 1)
    grey = cv2.warpAffine(grey, matrix, (w, h), borderValue=255)
    grey = np.clip((grey.astype(np.float32) - 40) * 1.25 + 25, 0, 255)
    for _ in range(rng.randrange(2, 6)):
        x, wide = rng.randrange(w - 6), rng.randrange(1, 5)
        grey[:, x:x + wide] = grey[:, x:x + wide] * 0.82 + rng.choice([0, 40])
    grey = _noise(grey, gen, 16)
    if rng.random() < 0.5:
        grey = cv2.threshold(cv2.GaussianBlur(grey, (3, 3), 0), 165, 255, cv2.THRESH_BINARY)[1]
    specks = gen.random(grey.shape) < 0.0008
    grey[specks] = 40
    return Image.fromarray(grey)


def blur(image: Image.Image, rng: random.Random, gen) -> Image.Image:
    a = np.array(image)
    scale = max(image.size) / 2000
    a = cv2.GaussianBlur(a, (0, 0), rng.uniform(1.3, 1.8) * scale)
    return Image.fromarray(_noise(a, gen, 2))


def lowres(image: Image.Image, rng: random.Random, gen) -> Image.Image:
    target = rng.randrange(960, 1100)
    ratio = target / max(image.size)
    return image.resize((round(image.width * ratio), round(image.height * ratio)), Image.LANCZOS)


def degrade(image: Image.Image, boxes: list[dict], kind: str, rng: random.Random, gen) -> Image.Image:
    if kind == "clean":
        return image
    if kind == "stamp":
        return stamp(image, boxes, rng)
    return {"photo": photo, "photocopy": photocopy, "blur": blur, "lowres": lowres}[kind](image, rng, gen)


def encode(image: Image.Image, kind: str, limit: int = 700_000) -> tuple[bytes, str]:
    """PNG for clean renders that fit, otherwise the best JPEG under the size limit."""
    if kind == "clean":
        buf = io.BytesIO()
        image.save(buf, "PNG", optimize=True)
        if buf.tell() <= limit:
            return buf.getvalue(), "png"
    start = {"photo": 82, "lowres": 82}.get(kind, 90)
    for quality in range(start, 30, -6):
        buf = io.BytesIO()
        image.save(buf, "JPEG", quality=quality)
        if buf.tell() <= limit:
            break
    return buf.getvalue(), "jpg"
