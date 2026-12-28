"""Record a live read for the video. THIS RUNS THE MODEL: the model server must be up and free.

    uv run python -m docs.video.record_live --bills <folder of bills> --data <new folder> --frames <new folder>

Starts the app on an empty data folder, uploads the bills through the page and takes a
screenshot every second until every bill has been read. Afterwards:

    uv run python -m docs.video.build --app-data <the --data folder> --live <the --frames folder>
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from app.store import ACCEPTED_SUFFIXES

from . import appdemo, storyboard


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m docs.video.record_live", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bills", type=Path, required=True)
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--frames", type=Path, required=True)
    p.add_argument("--endpoint", default="http://127.0.0.1:8077/v1")
    p.add_argument("--stub", action="store_true", help="made-up readings, only to try this script out")
    args = p.parse_args()
    from playwright.sync_api import sync_playwright

    files = sorted(f for f in args.bills.iterdir() if f.suffix.lower() in ACCEPTED_SUFFIXES)
    if not files:
        raise SystemExit("no bills in --bills")
    for folder in (args.data, args.frames):
        if folder.exists() and any(folder.iterdir()):
            raise SystemExit(f"the folder {folder.name} is not empty")
        folder.mkdir(parents=True, exist_ok=True)
    extra = ("--stub",) if args.stub else ("--endpoint", args.endpoint)
    frames = []
    with sync_playwright() as pw, appdemo.Server(args.data.resolve(), args.frames / "app.log", extra) as server:
        browser = pw.chromium.launch(channel="chrome")
        context = browser.new_context(viewport={"width": 1280, "height": 640}, device_scale_factor=1.5, reduced_motion="reduce")
        context.add_init_script(f"localStorage.setItem('reviewer', {json.dumps(storyboard.REVIEWER)})")
        page = context.new_page()
        page.goto(server.url)
        page.fill("#name", storyboard.BATCH_NAME)
        page.set_input_files("#files", [str(f) for f in files])
        page.click("#new-batch button[type=submit]")
        page.wait_for_selector("#bills button")
        started = time.monotonic()
        while True:
            name = f"{len(frames):05d}.jpg"
            page.screenshot(path=str(args.frames / name), type="jpeg", quality=95)
            frames.append({"file": name, "t": round(time.monotonic() - started, 2)})
            if page.evaluate("() => !!state.batch && state.batch.bills.every(b => b.state === 'read')"):
                break
            if page.locator("#alert").is_visible():
                raise SystemExit("the app says the model server is not running")
            page.wait_for_timeout(1000)
        for extra_frame in range(3):
            page.wait_for_timeout(1000)
            name = f"{len(frames):05d}.jpg"
            page.screenshot(path=str(args.frames / name), type="jpeg", quality=95)
            frames.append({"file": name, "t": round(time.monotonic() - started, 2)})
        browser.close()
    (args.frames / "frames.json").write_text(json.dumps({"frames": frames, "stub": args.stub}), encoding="utf-8")
    print(f"{len(frames)} frames over {frames[-1]['t']:.0f} s")


if __name__ == "__main__":
    main()
