"""Make a clean render look like what reaches a bookkeeper."""

import io
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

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
    # the ragged edge must not spill onto a neighbouring value, which has to stay readable
    covered = [b["box"] for b in boxes if b["f"] == name]
    for b in boxes:
        x0, y0, x1, y1 = b["box"]
        core = (int(x0), int(y0) + 3, int(x1), int(y1) - 3)
        if b["f"] != name and (b["f"] or b["l"]) and not any(_overlaps(core, c) for c in covered):
            out.paste(image.crop(core), core[:2])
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


def _smooth(shape, gen, cell: int) -> np.ndarray:
    """Slowly varying noise in 0..1, one value per `cell` pixels."""
    h, w = shape
    small = gen.random((h // cell + 2, w // cell + 2)).astype(np.float32)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def _thin_out(image: Image.Image, strength: np.ndarray) -> Image.Image:
    """Lighten the ink (not the paper) by a strength per pixel: 1 keeps it, 0 erases it."""
    a = np.array(image).astype(np.float32)
    return Image.fromarray((255 - (255 - a) * strength[..., None]).clip(0, 255).astype(np.uint8))


def fade(image: Image.Image, gen) -> Image.Image:
    """Old thermal paper: uneven grey print and pale bands."""
    w, h = image.size
    strength = 0.5 + 0.35 * _smooth((h, w), gen, max(40, w // 5))
    for _ in range(3):
        x, wide = int(gen.integers(0, w - w // 8)), int(gen.integers(w // 30, w // 10))
        strength[:, x:x + wide] *= 0.78
    for _ in range(2):
        y, tall = int(gen.integers(0, h - h // 10)), int(gen.integers(h // 40, h // 16))
        strength[y:y + tall] *= 0.8
    faded = _thin_out(image, np.clip(strength, 0.4, 1))
    return Image.fromarray((np.array(faded) * np.array([0.97, 0.96, 0.92])).astype(np.uint8))


def low_toner(image: Image.Image, gen) -> Image.Image:
    w, h = image.size
    strength = 0.55 + 0.4 * _smooth((h, w), gen, 160)
    strength *= np.where(_smooth((h, w), gen, 3) < 0.25, 0.6, 1.0)
    return _thin_out(image, strength)


def dot_matrix(image: Image.Image, gen) -> Image.Image:
    w, h = image.size
    pitch = max(3, round(max(w, h) / 650))
    yy, xx = np.mgrid[0:h, 0:w]
    dots = ((xx % pitch < pitch - 1) & (yy % pitch < pitch - 1)).astype(np.float32)
    ribbon = 0.75 + 0.25 * _smooth((h, w), gen, 90)
    return _thin_out(image, (0.3 + 0.7 * dots) * ribbon)


def _overlaps(a, b) -> bool:
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def _keep_clear(boxes: list[dict]) -> list[list[float]]:
    """Boxes that marks must stay out of; a blank field reserves the space beside its label."""
    return [[b["box"][0] - 60, b["box"][1] - 30, b["box"][2] + 320, b["box"][3] + 30]
            if b.get("x") == "blank" else b["box"] for b in boxes]


def handwriting(image: Image.Image, boxes: list[dict], rng: random.Random) -> Image.Image:
    """A short bookkeeper's note on blank paper next to a value. No numbers that could pass for a field."""
    out = image.copy()
    grey = np.array(image.convert("L"))
    unit = max(image.size) / 2000
    font = ImageFont.truetype(str(HERE / "fonts" / "PatrickHand-Regular.ttf"), int(38 * unit))
    words = rng.choice(["recd", "checked", "paid cash", "goods ok", "posted", "seen - RK", "to file", "ok"])
    x0, y0, x1, y1 = [int(v) for v in font.getbbox(words)]
    tile = Image.new("L", (x1 - x0 + 8, y1 - y0 + 8))
    ImageDraw.Draw(tile).text((4 - x0, 4 - y0), words, font=font, fill=235)
    tile = tile.rotate(rng.uniform(-9, 9), expand=True, resample=Image.BICUBIC)
    keep = _keep_clear(boxes)
    values = [b["box"] for b in boxes if b["f"]]
    for _ in range(800):
        if not values:          # a page of terms
            break
        b = rng.choice(values)
        x = int(b[0] + rng.uniform(-260, 260) * unit)
        y = int(b[1] + rng.uniform(-110, 110) * unit)
        area = [x, y, x + tile.width, y + tile.height]
        if x < 0 or y < 0 or area[2] >= out.width or area[3] >= out.height:
            continue
        if any(_overlaps(area, k) for k in keep) or grey[y:area[3], x:area[2]].min() < 200:
            continue
        out.paste((28, 45, 140), (x, y), tile)
        break
    return out


def print_look(image: Image.Image, boxes: list[dict], slot, rng: random.Random, gen) -> Image.Image:
    """What happens on the paper before it is captured: the printer, then the bookkeeper's pen."""
    if slot.faded:
        image = fade(image, gen)
    elif slot.print_style != "laser":
        image = {"low_toner": low_toner, "dot_matrix": dot_matrix}[slot.print_style](image, gen)
    if slot.case_type != "blank_field" and rng.random() < 0.25:
        image = handwriting(image, boxes, rng)
    return image


def _motion(a: np.ndarray, length: float, angle: float) -> np.ndarray:
    size = max(3, int(length) | 1)
    kernel = np.zeros((size, size), np.float32)
    kernel[size // 2] = 1
    turn = cv2.getRotationMatrix2D((size // 2, size // 2), angle, 1)
    kernel = cv2.warpAffine(kernel, turn, (size, size))
    return cv2.filter2D(a, -1, kernel / kernel.sum())


def _defocus(a: np.ndarray, radius: float) -> np.ndarray:
    r = int(np.ceil(radius))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    disk = np.clip(radius + 0.5 - np.hypot(xx, yy), 0, 1).astype(np.float32)
    return cv2.filter2D(a, -1, disk / disk.sum())


def _creases(page: np.ndarray, rng: random.Random) -> np.ndarray:
    """One or two folds, each with a brightness step and a thin shadow line."""
    h, w = page.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    light = np.ones((h, w), np.float32)
    folds = [yy - h * rng.uniform(0.3, 0.7) - (xx - w / 2) * rng.uniform(-0.04, 0.04)]
    if rng.random() < 0.6:
        folds.append(xx - w * rng.uniform(0.35, 0.65) - (yy - h / 2) * rng.uniform(-0.04, 0.04))
    for d in folds:
        step = rng.uniform(0.09, 0.17) * rng.choice([-1, 1])
        light *= 1 - step * (0.5 + 0.5 * np.tanh(d / 3)) * np.exp(-np.abs(d) / (0.35 * max(h, w)))
        light *= 1 - 0.2 * np.exp(-(d / 3.0) ** 2)
    return (page * light[..., None]).clip(0, 255).astype(np.uint8)


def _shadow(shape, rng: random.Random) -> np.ndarray:
    """Darkening cast by the hand and phone, coming in from one side."""
    H, W = shape
    size = max(H, W)
    mask = np.zeros((H, W), np.uint8)
    side = rng.choice([0, 1])
    cx = 0 if side == 0 else W
    cy = int(H * rng.uniform(0.55, 1.0))
    cv2.ellipse(mask, (cx, cy), (int(W * rng.uniform(0.4, 0.65)), int(size * rng.uniform(0.14, 0.24))),
                rng.uniform(-35, 35), 0, 360, 255, -1)
    cv2.circle(mask, (int(W * rng.uniform(0.25, 0.75)), H), int(size * rng.uniform(0.1, 0.18)), 255, -1)
    soft = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), size * 0.018)
    return 1 - rng.uniform(0.3, 0.42) * soft


def photo_hard(image: Image.Image, rng: random.Random, gen) -> Image.Image:
    page = _creases(np.array(image), rng)
    h, w = page.shape[:2]
    cut = rng.random() < 0.5  # else the page is small in the frame
    margin = int((0.1 if cut else 0.17) * max(w, h))
    W, H = w + 2 * margin, h + 2 * margin
    turn = np.radians(rng.choice([-1, 1]) * rng.uniform(3.5, 8))
    rot = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    j = min(w, h) * 0.06
    dst = (src - [w / 2, h / 2]) @ rot.T + [W / 2, H / 2]
    dst = np.float32([[x + rng.uniform(-j, j), y + rng.uniform(-j, j)] for x, y in dst])
    matrix = cv2.getPerspectiveTransform(src, dst)

    # gentle paper curl: a smooth displacement applied to page, outline and ink alike
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    bend = min(w, h) * 0.012
    mx = xx + bend * rng.uniform(0.6, 1.2) * np.sin(yy / H * np.pi * rng.uniform(1.5, 2.5) + rng.uniform(0, 6))
    my = yy + bend * rng.uniform(0.6, 1.2) * np.sin(xx / W * np.pi * rng.uniform(1.0, 2.0) + rng.uniform(0, 6))

    def place(a):
        return cv2.remap(cv2.warpPerspective(a, matrix, (W, H)), mx, my, cv2.INTER_LINEAR)

    ink = place((cv2.cvtColor(page, cv2.COLOR_RGB2GRAY) < 190).astype(np.uint8) * 255)
    mask = place(np.full((h, w), 255, np.uint8))[..., None] / 255.0
    desk = np.array(rng.choice([(96, 72, 52), (70, 72, 78), (140, 118, 92), (48, 60, 50)]), np.float32)
    grain = cv2.GaussianBlur(gen.normal(0, 30, (H, W)).astype(np.float32), (0, 0), 3)
    out = place(page) * mask + np.clip(desk + grain[..., None], 0, 255) * (1 - mask)

    angle = rng.uniform(0, 2 * np.pi)
    ramp = (xx / W - 0.5) * np.cos(angle) + (yy / H - 0.5) * np.sin(angle)
    light = (0.87 + 0.28 * ramp) * _shadow((H, W), rng)
    out = (out * light[..., None] * np.array([1.0, 0.97, 0.91])).clip(0, 255).astype(np.uint8)

    ys, xs = np.nonzero(ink > 80)
    assert xs.min() > 2 and ys.min() > 2 and xs.max() < W - 3 and ys.max() < H - 3, "text left the frame"
    if cut:  # one side of the frame slices into the paper's margin, never into text
        pad = 6
        side = rng.randrange(4)
        out = out[max(0, ys.min() - pad) if side == 0 else 0:min(H, ys.max() + pad) if side == 1 else H,
                  max(0, xs.min() - pad) if side == 2 else 0:min(W, xs.max() + pad) if side == 3 else W]
    scale = rng.uniform(2050, 2250) / max(out.shape[:2])
    out = cv2.resize(out, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    if rng.random() < 0.5:
        out = _motion(out, rng.uniform(5, 6), rng.uniform(0, 180))
    else:
        out = cv2.GaussianBlur(out, (0, 0), rng.uniform(1.0, 1.3))
    return Image.fromarray(_noise(out, gen, 6.5))


def photocopy_hard(image: Image.Image, rng: random.Random, gen) -> Image.Image:
    grey = np.array(image.convert("L")).astype(np.float32)
    h, w = grey.shape
    ys, xs = np.nonzero(grey < 190)
    text_left, text_right = xs.min(), xs.max()
    # first copy: softened, then strokes thicken or thin
    grey = cv2.GaussianBlur(grey, (0, 0), 0.9)
    kernel = np.ones((2, 2), np.uint8)
    if rng.random() < 0.5:
        grey = cv2.erode(grey, kernel)     # heavier strokes
    else:
        grey = cv2.addWeighted(cv2.dilate(grey, kernel), 0.4, grey, 0.6, 0)  # thinner strokes
    grey = np.clip((grey - 128) * 1.35 + 134, 0, 255)
    # second copy: patchy toner that breaks strokes, and lost contrast
    patchy = _smooth((h, w), gen, 4)
    grey = np.where(patchy > 0.8, grey + (255 - grey) * 0.3, grey)
    grey = 62 + grey * (168 / 255)
    for _ in range(rng.randrange(4, 9)):
        x, wide = rng.randrange(w - 8), rng.randrange(1, 6)
        grey[:, x:x + wide] = grey[:, x:x + wide] * 0.85 + rng.choice([0, 0, 55])
    # dark band down one edge, fading out before it reaches solid text
    band = max(30, int(min(text_left, w - text_right) * 1.15))
    fall = np.clip(1 - np.arange(w) / band, 0, 1) ** 0.6
    if rng.random() < 0.5:
        fall = fall[::-1]
    grey = grey * (1 - 0.62 * fall)
    grey = _noise(grey.clip(0, 255), gen, 13)
    specks = gen.random(grey.shape) < 0.0015
    grey[specks] = 50
    skew = rng.choice([-1, 1]) * rng.uniform(1.2, 3.0)
    turned = Image.fromarray(grey).rotate(skew, expand=True, resample=Image.BICUBIC, fillcolor=228)
    scale = min(1.0, 2200 / max(turned.size))
    return turned.resize((round(turned.width * scale), round(turned.height * scale)), Image.LANCZOS)


def blur_hard(image: Image.Image, rng: random.Random, gen) -> Image.Image:
    a = np.array(image)
    scale = max(image.size) / 2000
    if rng.random() < 0.5:
        a = _defocus(a, rng.uniform(3.0, 3.6) * scale)
    else:
        a = _motion(a, rng.uniform(7, 8.9) * scale, rng.uniform(0, 180))
    return Image.fromarray(_noise(a, gen, 3))


def lowres_hard(image: Image.Image, rng: random.Random, gen) -> Image.Image:
    """Forwarded through a chat app: shrunk and recompressed, then saved once more by encode()."""
    roll = image.height > 1.4 * image.width + 100  # a thermal roll: large print for its size
    target = rng.randrange(720, 800) if roll else rng.randrange(780, 870)
    ratio = target / max(image.size)
    small = image.resize((round(image.width * ratio), round(image.height * ratio)), Image.BICUBIC)
    buf = io.BytesIO()
    small.save(buf, "JPEG", quality=rng.randrange(40, 52))
    return Image.open(buf).convert("RGB")


def _ink(out: np.ndarray, layer: Image.Image, colour: tuple, strength: float) -> np.ndarray:
    """Multiply translucent ink over the page, so dark print underneath stays dark."""
    a = np.array(layer).astype(np.float32)[..., None] / 255 * strength
    return out * (1 - a * (1 - np.array(colour, np.float32) / 255))


def stamp_hard(image: Image.Image, boxes: list[dict], rng: random.Random) -> Image.Image:
    """Stamps and pen strokes that run across some values without hiding them."""
    page = stamp(image, [b for b in boxes if b["f"] or b["l"] or b.get("x")], rng)
    unit = max(image.size) / 2000
    font = ImageFont.truetype(str(HERE / "fonts" / "NotoSans.ttf"), int(46 * unit))
    values = [b["box"] for b in boxes if b["f"] and b["f"] not in ("round_off", "doc_type")]
    keep = [k for k, b in zip(_keep_clear(boxes), boxes) if b.get("x")]
    targets = [v for v in rng.sample(values, len(values)) if not any(_overlaps(v, k) for k in keep)]
    out = np.array(page).astype(np.float32)

    for box in targets[:2]:
        w, h = int(330 * unit), int(140 * unit)
        tile = Image.new("L", (w, h))
        d = ImageDraw.Draw(tile)
        d.rounded_rectangle([4, 4, w - 4, h - 4], radius=18 * unit, outline=255, width=max(3, int(6 * unit)))
        d.text((w / 2, h / 2), rng.choice(["RECEIVED", "PAID", "VERIFIED", "ENTERED"]), font=font, fill=255, anchor="mm")
        tile = tile.rotate(rng.uniform(-22, 22), expand=True, resample=Image.BICUBIC)
        layer = Image.new("L", image.size)
        cx = (box[0] + box[2]) / 2 + rng.uniform(-80, 80) * unit
        cy = (box[1] + box[3]) / 2 + rng.uniform(-35, 35) * unit
        layer.paste(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)))
        out = _ink(out, layer, rng.choice([(60, 80, 200), (200, 40, 60), (120, 50, 160)]), 0.62)

    pen = Image.new("L", image.size)
    d = ImageDraw.Draw(pen)
    width = max(2, int(3 * unit))
    for x0, y0, x1, y1 in targets[2:5]:
        rise = (y1 - y0) * rng.uniform(0.8, 1.2)
        start = x0 + (x1 - x0) * rng.uniform(0, 0.5)
        points = [(start - 20 * unit, y1 + rise * 0.4), (start + 25 * unit, y0 - rise * 0.3),
                  (start + 35 * unit, y1), (start + 110 * unit, y0 - rise * 0.6)]
        d.line(points, fill=255, width=width, joint="curve")
    total = next((b["box"] for b in boxes if b["f"] == "invoice_total"), None)
    if total:
        d.arc([total[0] - 30 * unit, total[1] - 14 * unit, total[2] + 34 * unit, total[3] + 16 * unit],
              20, 350, fill=255, width=width)
    out = _ink(out, pen.filter(ImageFilter.GaussianBlur(0.6)), (35, 55, 175), 0.8)
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def degrade(image: Image.Image, boxes: list[dict], slot, rng: random.Random, gen) -> Image.Image:
    kind, hard = slot.degradation, slot.severity == "hard"
    if kind == "clean":
        return image
    if kind == "stamp":
        return (stamp_hard if hard else stamp)(image, boxes, rng)
    if slot.faded and kind == "photocopy":  # a plain copy: the heavy copier effects would erase faded print
        matrix = cv2.getRotationMatrix2D((image.width / 2, image.height / 2), rng.choice([-1, 1]) * rng.uniform(1, 2.5), 1)
        grey = cv2.warpAffine(np.array(image.convert("L")), matrix, image.size, borderValue=240)
        return Image.fromarray(_noise(grey, gen, 9))
    mild = {"photo": photo, "photocopy": photocopy, "blur": blur, "lowres": lowres}
    strong = {"photo": photo_hard, "photocopy": photocopy_hard, "blur": blur_hard, "lowres": lowres_hard}
    return (strong if hard else mild)[kind](image, rng, gen)


def encode(image: Image.Image, slot, limit: int = 700_000) -> tuple[bytes, str]:
    """PNG for clean renders that fit, otherwise the best JPEG under the size limit."""
    kind, hard = slot.degradation, slot.severity == "hard"
    if kind == "clean":
        buf = io.BytesIO()
        image.save(buf, "PNG", optimize=True)
        if buf.tell() <= limit:
            return buf.getvalue(), "png"
    start = {"photo": 82, "lowres": 82}.get(kind, 90)
    if hard:
        start = {"photo": 48, "lowres": 55, "photocopy": 72}.get(kind, start)
    for quality in range(start, 25, -6):
        buf = io.BytesIO()
        image.save(buf, "JPEG", quality=quality)
        if buf.tell() <= limit:
            break
    return buf.getvalue(), "jpg"
