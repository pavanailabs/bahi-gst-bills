"""Frames: what a beat is made of, how one frame is drawn, and how they become a video.

A beat is a list of pictures. Each is either shown for a set number of frames (a movement) or
"held", sharing whatever time the narration leaves over in proportion to its weight.
"""

from __future__ import annotations

import subprocess
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FPS = 30
W, H, CONTENT_H = 1920, 1080, 960
BLUE = (35, 70, 160)


@dataclass(frozen=True)
class Pic:
    base: str                                # image file
    cam: tuple[int, int, int] | None = None  # (x, y, width) of the part of the image shown, 2:1
    cursor: tuple[float, float] | None = None   # in the image's own pixels
    ripple: float | None = None              # 0..1, a click
    badge: str = ""                          # a chip such as a key press, bottom right
    note: str = ""                           # a chip bottom centre


@dataclass
class Item:
    pic: Pic
    frames: int = 1
    weight: float = 0.0                      # > 0: a hold, stretched to fill the narration


def move(pic: Pic, frames: int = 1) -> Item:
    return Item(pic, frames)


def hold(pic: Pic, weight: float = 1.0) -> Item:
    return Item(pic, 9, weight)              # never shorter than 0.3 s


def ease(t: float) -> float:
    return t * t * (3 - 2 * t)


def stretch(items: list[Item], at_least: int) -> list[Item]:
    """Give the holds the time that is left so that the beat lasts ``at_least`` frames or more."""
    used = sum(i.frames for i in items)
    weights = sum(i.weight for i in items)
    spare = max(0, at_least - used)
    if not weights:
        items = items[:-1] + [replace(items[-1], frames=items[-1].frames + spare)]
        return items
    out, given, seen = [], 0, 0.0
    for item in items:
        seen += item.weight
        share = round(spare * seen / weights) - given
        given += share
        out.append(replace(item, frames=item.frames + share))
    return out


def font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("/System/Library/Fonts/SFNS.ttf", "/System/Library/Fonts/Helvetica.ttc", "DejaVuSans.ttf"):
        try:
            face = ImageFont.truetype(name, size)
            if "SFNS" in name:
                face.set_variation_by_name("Semibold")
            return face
        except OSError:
            continue
    return ImageFont.load_default(size)


def _arrow() -> Image.Image:
    shape = [(0, 0), (0, 34), (8, 27), (14, 40), (21, 37), (15, 24), (25, 24)]
    big = Image.new("RGBA", (31 * 4, 46 * 4), (0, 0, 0, 0))
    draw = ImageDraw.Draw(big)
    points = [((x + 2) * 4, (y + 2) * 4) for x, y in shape]
    draw.polygon(points, fill=(20, 20, 20, 255))
    draw.line(points + points[:1], fill=(255, 255, 255, 255), width=10, joint="curve")
    return big.resize((31 * 3 // 2, 46 * 3 // 2), Image.LANCZOS)


ARROW = _arrow()


def _chip(frame: Image.Image, text: str, at: str) -> None:
    draw = ImageDraw.Draw(frame)
    face = font(34)
    width = int(draw.textlength(text, font=face)) + 56
    x, y = ((W - width) // 2 if at == "centre" else W - width - 30, CONTENT_H - 96)
    draw.rounded_rectangle((x, y, x + width, y + 66), 12, fill=(28, 31, 35), outline=(255, 255, 255), width=2)
    draw.text((x + 28, y + 33), text, font=face, fill=(255, 255, 255), anchor="lm")


@lru_cache(maxsize=6)
def _load(path: str) -> Image.Image:
    return Image.open(path).convert("RGB")


@lru_cache(maxsize=12)
def _view(path: str, cam) -> Image.Image:
    image = _load(path)
    if cam:
        x, y, width = cam
        image = image.crop((x, y, x + width, y + width // 2))
    if image.size != (W, CONTENT_H):
        image = image.resize((W, CONTENT_H), Image.LANCZOS)
    return image


def compose(pic: Pic, band: str) -> Image.Image:
    frame = Image.new("RGB", (W, H), "white")
    content = _view(pic.base, pic.cam).copy()
    if pic.cursor:
        x, y, width = pic.cam or (0, 0, _load(pic.base).width)
        cx, cy = (pic.cursor[0] - x) * W / width, (pic.cursor[1] - y) * W / width
        if pic.ripple is not None:
            r = 12 + 46 * pic.ripple
            ring = Image.new("RGBA", content.size, (0, 0, 0, 0))
            ImageDraw.Draw(ring).ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*BLUE, int(255 * (1 - pic.ripple))),
                                         width=7, fill=(*BLUE, int(70 * (1 - pic.ripple))))
            content.paste(ring, (0, 0), ring)
        content.paste(ARROW, (int(cx) - 3, int(cy) - 3), ARROW)
    frame.paste(content, (0, 0))
    if pic.badge:
        _chip(frame, pic.badge, "right")
    if pic.note:
        _chip(frame, pic.note, "centre")
    frame.paste(_load(band), (0, CONTENT_H))
    return frame


WORKERS = 5                      # scenes encoded at the same time


def _encode_scene(band: str, items: list[Item], out: Path) -> None:
    """Frames go to ffmpeg through a pipe."""
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
               "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-threads", "2",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(out)]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    last, data = None, b""
    for item in items:
        if item.pic != last:
            last, data = item.pic, compose(item.pic, band).tobytes()
        for _ in range(item.frames):
            process.stdin.write(data)
    process.stdin.close()
    if process.wait():
        raise RuntimeError(f"ffmpeg failed on {out.name}")


def encode(path: Path, segments: list[tuple[str, list[Item]]], audio: Path) -> None:
    """``segments`` is (caption strip image, items) per scene. Each scene becomes a file; they are joined unchanged."""
    # The picture first, then the sound. (ffmpeg 9.1's AAC encoder loops for ever on this narration at 192k.)
    parts = [audio.with_name(f"scene-{n:02d}.mp4") for n in range(len(segments))]
    with ProcessPoolExecutor(WORKERS) as pool:
        for job in [pool.submit(_encode_scene, band, items, out) for (band, items), out in zip(segments, parts)]:
            job.result()
    listed = audio.with_name("scenes.txt")
    listed.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    silent = audio.with_name("silent.mp4")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-i", str(listed),
                    "-c", "copy", str(silent)], check=True)
    add_sound(silent, audio, path)


def add_sound(video: Path, audio: Path, out: Path) -> None:
    """ffmpeg 9.1's own AAC encoder can loop for ever on some narration, so give it a minute and
    then try another way."""
    for encoder, bitrate in (("aac", "128k"), ("aac_at", "128k"), ("aac", "96k")):
        try:
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-i", str(audio),
                            "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000", "-c:a", encoder, "-b:a", bitrate,
                            "-map_metadata", "-1", "-movflags", "+faststart", str(out)], check=True, timeout=60)
            return
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc:
            print(f"adding the sound with {encoder} at {bitrate} failed ({type(exc).__name__}); trying another way")
    raise RuntimeError("could not add the sound")
