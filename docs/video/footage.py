"""Footage of a live read, sped up to fit its scene."""

from __future__ import annotations

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .frames import CONTENT_H, FPS, W, Pic, move

FIT = f"scale={W}:{CONTENT_H}:force_original_aspect_ratio=decrease,pad={W}:{CONTENT_H}:(ow-iw)/2:(oh-ih)/2:white"


def made_up(source: Path) -> bool:
    """Whether the footage is a trial run of record_live with made-up readings."""
    listed = source / "frames.json"
    return listed.is_file() and json.loads(listed.read_text(encoding="utf-8")).get("stub", False)


def items(source: Path, seconds: float, work: Path) -> list:
    """``source`` is a video, or a folder of frames with (from record_live) frames.json."""
    count = round(seconds * FPS)
    if source.is_dir():
        listed = source / "frames.json"
        if listed.is_file():
            frames = json.loads(listed.read_text(encoding="utf-8"))["frames"]
            files, times = [source / f["file"] for f in frames], [f["t"] for f in frames]
        else:
            files = sorted(p for p in source.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
            times = list(range(len(files)))
        if len(files) < 2:
            raise SystemExit("--live needs a video or a folder of frames")
        real = times[-1] - times[0]
        picked, at = [], 0
        for i in range(count):
            moment = times[0] + real * i / max(1, count - 1)
            while at + 1 < len(times) and times[at + 1] <= moment:
                at += 1
            picked.append(files[at])
    else:
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(source)], capture_output=True, text=True, check=True)
        real = float(probe.stdout)
        picked = None
    out = work / "live"
    out.mkdir()
    if picked is None:
        chain, inputs = f"fps={count / real:.6f},{FIT}", ["-i", str(source)]
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs, "-vf", chain,
                        "-frames:v", str(count), str(out / "%05d.png")], check=True)
        picked = sorted(out.glob("*.png"))
    else:
        converted = {path: out / f"{n:05d}.png" for n, path in enumerate(dict.fromkeys(picked))}

        def convert(pair) -> None:
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(pair[0]), "-vf", FIT,
                            str(pair[1])], check=True)

        with ThreadPoolExecutor(5) as pool:
            list(pool.map(convert, converted.items()))
        picked = [converted[p] for p in picked]
    faster = real / (count / FPS)
    note = ("Trial footage, made-up readings" if source.is_dir() and made_up(source) else "Live read on this laptop") + (f", sped up {faster:.0f}x" if faster >= 1.5 else "")
    return [move(Pic(str(p), note=note)) for p in picked]
