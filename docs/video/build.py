"""uv run python -m docs.video.build --app-data <Bahi data folder with a read batch>

Writes docs/video/build/bahi-demo.mp4 and docs/video/script.md. Needs the ``gen`` extra
(Playwright and Google Chrome), ffmpeg and, for the computer voice, macOS ``say``.
It never calls the model: see appdemo.py.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import statistics
import subprocess
from pathlib import Path

from bahi.gstin import check_char

from . import appdemo, audio, eleven, footage, numbers, slides, storyboard
from .frames import CONTENT_H, FPS, W, Pic, encode, hold, move, stretch

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BUILD = HERE / "build"
LEAD, TAIL = 0.3, 0.4            # silence around each scene's narration, seconds
LIMIT = 178.0
APP_SCENES = ("start", "reading", "accepted", "total", "injection", "gstin", "export")
ORDER = ("problem", "stakes", "gap", "what", *APP_SCENES, "how", "results", "failures", "close")


def arguments() -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m docs.video.build", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--app-data", type=Path, required=True, help="Bahi data folder holding a batch that was read")
    p.add_argument("--batch", help="batch folder name, if there are several (default: the newest)")
    p.add_argument("--live", type=Path, help="footage of a live read: an mp4, or a folder from record_live")
    p.add_argument("--eleven", action="store_true", help="the narrator's voice from ElevenLabs, see eleven.py")
    p.add_argument("--tables", type=Path, help="default: results/tables, or the development tables inside it")
    p.add_argument("--results", type=Path, default=REPO / "results")
    p.add_argument("--out", type=Path, default=BUILD / "bahi-demo.mp4")
    return p.parse_args()


def default_tables() -> Path:
    tables = REPO / "results" / "tables"
    if (tables / "headline.json").is_file():
        return tables
    runs = sorted(tables.glob("*-test")) or sorted(tables.glob("*-dev"))
    if not runs:
        raise SystemExit("there are no result tables; run the evaluation first")
    return runs[0]


def slide_items(page, html: str, steps: int, name: str, work: Path, shown: int = 0) -> list:
    """Each build step fades in over 0.3 s and then stays; the last one stays longest."""
    page.set_content(html)
    page.wait_for_load_state("networkidle")
    items, count = [], 0

    def shot(at: float) -> Pic:
        nonlocal count
        page.evaluate("n => seek(n)", at)
        path = work / f"{name}-{count:03d}.png"
        count += 1
        page.screenshot(path=str(path))
        return Pic(str(path))

    items.append(hold(shot(shown), 0.3))
    for step in range(shown, steps):
        for i in range(1, 9):
            items.append(move(shot(step + i / 8)))
        items.append(hold(shot(step + 1), 2.0 if step == steps - 1 else 1.0))
    return items


def wrong_digit() -> tuple[str, str]:
    """A made-up GSTIN with one digit mistyped, and as it should be."""
    first14 = "29AAAZK1234K1Z"
    right = first14 + check_char(first14)
    return right.replace("1234", "1284"), right


def main() -> None:
    args = arguments()
    os.nice(10)
    from playwright.sync_api import sync_playwright

    work = BUILD / "work"
    shots = work / "shots"
    shutil.rmtree(work, ignore_errors=True)
    shots.mkdir(parents=True)

    batch = appdemo.prepare(args.app_data.expanduser(), work / "data", "client-a-october",
                            storyboard.BATCH_NAME, args.batch)
    chosen = appdemo.choose(batch, storyboard.BILLS)
    tables = args.tables or default_tables()
    data = numbers.look_up(tables, args.results)
    draft = list(data["draft"])
    if (args.app_data / "fixture.json").is_file():
        draft.append("the batch was rebuilt from recorded development reads")

    if args.live and footage.made_up(args.live):
        draft.append("the live footage is a trial with made-up readings")

    # --- what is said -----------------------------------------------------------------
    median = statistics.median(r.seconds for r in batch.results().values())
    values = dict(data) | {"seconds_say": f"{median:.0f} seconds", "seconds_show": f"{median:.0f} s"}
    scenes = []
    for scene in ORDER:
        key = scene
        if scene in ("accepted", "total", "injection", "gstin"):
            if scene not in chosen:
                continue
            key = f"{scene}.{chosen[scene][1]}" if chosen[scene][1] else scene
        say, caption = (text.format(**values) for text in storyboard.SCENES[key])
        if scene == "reading" and args.live:
            caption = f"A live read, sped up. About {values['seconds_show']} per bill"
        scenes.append({"id": scene, "say": say, "caption": caption})

    voices = HERE / "voice"
    narrator = None
    if args.eleven:
        if draft:
            raise SystemExit(f"no paid takes for a draft: {'; '.join(draft)}")
        narrator = eleven.Narrator(voices, {s["id"]: s["say"] for s in scenes})
        print(f"new takes: {narrator.missing() or 'none'}, {sum(narrator.missing().values())} characters")
    for scene in scenes:
        scene["wav"], scene["spoken"], scene["mine"] = audio.narrate(
            scene["id"], scene["say"], work, voices, storyboard.VOICE, storyboard.RATE, narrator)

    # --- what is seen -----------------------------------------------------------------
    target = REPO / "data" / "target"
    files = []
    upload = work / "upload"
    upload.mkdir()
    for bill in batch.bills:
        copy = upload / bill["filename"]
        shutil.copyfile(batch.source(bill), copy)
        files.append(copy)
    example = chosen.get("accepted", (batch.bills[0], ""))[0]
    supplier = batch.results()[example["id"]].fields["supplier_name"].raw or "Shree Traders"
    collage = [p for n in storyboard.COLLAGE if (p := target / "dev" / n).is_file()]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        slide = browser.new_page(viewport={"width": W, "height": CONTENT_H})
        pages = {
            "problem": lambda: slides.problem(collage),
            "stakes": lambda: slides.stakes(*wrong_digit(), storyboard.REGISTRATIONS),
            "gap": lambda: slides.gap(data),
            "what": slides.what,
            "how": lambda: slides.how(batch.pages(example["id"])[0], supplier),
            "results": lambda: slides.results(data),
            "failures": lambda: slides.failures(data),
            "close": lambda: slides.close(storyboard.REPO_URL, storyboard.DEMO_URL, data),
        }
        by_id = {s["id"]: s for s in scenes}
        for name, build in pages.items():
            by_id[name]["items"] = slide_items(slide, *build(), name, shots)

        with appdemo.Server(work / "data", work / "app.log") as server:
            stage = appdemo.Stage(browser, server.url, shots, storyboard.REVIEWER)
            demo = appdemo.Demo(stage, batch, chosen, storyboard.SPOTS)
            by_id["start"]["items"] = demo.start(files)
            if args.live:
                seconds = by_id["reading"]["spoken"] + LEAD + TAIL
                by_id["reading"]["items"] = footage.items(args.live, max(seconds, 10.0), shots)
            else:
                by_id["reading"]["items"] = demo.reading()
            demo.finished_reading()
            for name in ("accepted", "total", "injection", "gstin"):
                if name in by_id:
                    by_id[name]["items"] = getattr(demo, name)()
            by_id["export"]["items"] = demo.export(work / "purchase-register.csv")
            stage.context.close()

        strip = browser.new_page(viewport={"width": W, "height": 120})
        for number, scene in enumerate(scenes):
            app = scene["id"] in APP_SCENES
            strip.set_content(slides.band(scene["caption"], "Synthetic bills" if app else "",
                                          "DRAFT" if draft else ""))
            scene["band"] = str(shots / f"band-{number:02d}.png")
            strip.screenshot(path=scene["band"])
        browser.close()

    # --- together ---------------------------------------------------------------------
    clock, parts = 0, []
    for scene in scenes:
        need = math.ceil((scene["spoken"] + LEAD + TAIL) * FPS)
        scene["items"] = stretch(scene["items"], need)
        scene["frames"] = sum(i.frames for i in scene["items"])
        scene["start"] = clock / FPS
        clock += scene["frames"]
        parts.append((scene["wav"], LEAD, scene["frames"] / FPS))
    total = clock / FPS
    for scene in scenes:
        length = scene["frames"] / FPS
        print(f"{scene['start']:6.1f}  {scene['id']:10s} {length:5.1f} s (speech {scene['spoken']:4.1f})"
              + ("" if scene["mine"] else "  stand-in voice"))
    print(f"total {total:.1f} s")
    if total > LIMIT:
        raise SystemExit(f"{total:.1f} s is over the {LIMIT:.0f} s limit; shorten the narration in storyboard.py")
    audio.join(parts, work / "narration.wav")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    encode(args.out, [(s["band"], s["items"]) for s in scenes], work / "narration.wav")

    stills(args.out, scenes)
    script(scenes, total, draft)
    for why in draft:
        print(f"DRAFT: {why}")
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "format=duration:stream=codec_name,width,height,pix_fmt,r_frame_rate",
                            "-of", "json", str(args.out)], capture_output=True, text=True, check=True)
    print(json.dumps(json.loads(probe.stdout), separators=(",", ":")))
    print(args.out)


def stills(video: Path, scenes: list[dict]) -> None:
    """Frames to look over: two from each scene."""
    folder = BUILD / "stills"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    for number, scene in enumerate(scenes):
        for tag, part in (("a", 0.45), ("b", 0.93)):
            at = scene["start"] + part * scene["frames"] / FPS
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{at:.2f}", "-i", str(video),
                            "-frames:v", "1", str(folder / f"{number:02d}-{scene['id']}-{tag}.png")], check=True)


SEEN = {
    "problem": "Synthetic bills piling up", "stakes": "One mistyped digit, and no match in GSTR-2B",
    "gap": "Values that all look fine, one of them wrong", "what": "Name, and accept / check / left blank",
    "start": "App: name the batch, choose the files, start", "reading": "App: bills being read, sped up",
    "accepted": "App: a bill where every field is accepted", "total": "App: the problem box; leave the bill out",
    "injection": "App: the planted text on the page; the bill is held",
    "gstin": "App: zoom on the GSTIN, press Enter", "export": "App: purchase register and CSV download",
    "how": "Diagram: page, reads, checks, accept / review / abstain", "results": "Chart of the results",
    "failures": "What still goes wrong", "close": "What the accountant gains, the cost, the one command, the addresses",
}


def script(scenes: list[dict], total: float, draft: list[str]) -> None:
    def clock(seconds: float) -> str:
        return f"{int(seconds // 60)}:{int(seconds % 60):02d}"

    lines = ["# Screenplay", "",
             "Written by `uv run python -m docs.video.build`; change the words in `storyboard.py`, not here.", ""]
    if draft:
        lines += [f"**DRAFT: {'; '.join(draft)}.**", ""]
    lines += [
        "The narrator is a synthetic voice." if all(s["mine"] for s in scenes) else "Drafts use a stand-in voice.",
        "To use a recording instead, save one file per scene, named after it, in `docs/video/voice/` "
        "(`problem.m4a`, for example; `.wav`, `.mp3` and `.aiff` also work) and build again.",
        f"The video is {total:.0f} seconds long and may not pass {LIMIT:.0f}.", "",
        "| Time | Scene | On screen | What is said |", "|---|---|---|---|"]
    for scene in scenes:
        end = scene["start"] + scene["frames"] / FPS
        lines.append(f"| {clock(scene['start'])} to {clock(end)} | `{scene['id']}` | {SEEN[scene['id']]} "
                     f"| {scene['say']} |")
    (HERE / "script.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
