"""The app scenes: the real app, driven by Playwright, one screenshot per state.

The page is 1280x640 at a device scale of 3, so a screenshot is 3840x1920 and can be cropped to
half its width and still be sharp. The cursor, clicks and key presses are drawn on afterwards.

No model is ever called: the app is started with an endpoint that does not exist, on a copy of a
batch that has already been read. The upload and the reading are replayed to the page from that
batch's recorded results.
"""

from __future__ import annotations

import difflib
import json
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests
from PIL import Image

from app.review import effective
from app.store import Batch
from bahi.schemas import FIELDS, Reason

from .frames import FPS, Pic, ease, hold, move

REPO = Path(__file__).resolve().parents[2]
PORT = 5078
NOWHERE = "http://127.0.0.1:9/v1"
SCALE = 3
VIEW = (1280, 640)
FULL = (0, 0, 3840)
RIGHT = (1200, 0, 2640)          # the page and the panel
LOW = (1200, 600, 2640)          # the same, further down


# --- The batch ---------------------------------------------------------------------------------


def prepare(app_data: Path, work: Path, slug: str, name: str, batch_id: str | None) -> Batch:
    """A copy of one batch, as it was before anyone reviewed it. The original is never written to."""
    found = sorted(p.parent for p in app_data.glob("*/batch.json"))
    if batch_id:
        found = [p for p in found if p.name == batch_id]
    if not found:
        raise SystemExit(f"no batch in the --app-data folder{f' named {batch_id}' if batch_id else ''}")
    source = max(found, key=lambda p: (p / "batch.json").stat().st_mtime)
    shutil.rmtree(work, ignore_errors=True)
    folder = work / slug
    shutil.copytree(source, folder, ignore=shutil.ignore_patterns("decisions.jsonl", "export", "batch.tmp"))
    meta = json.loads((folder / "batch.json").read_text(encoding="utf-8"))
    (folder / "batch.json").write_text(json.dumps(meta | {"name": name}, ensure_ascii=False), encoding="utf-8")
    batch = Batch(folder)
    unread = [b["filename"] for b in batch.bills if b["id"] not in batch.results()]
    if unread:
        raise SystemExit(f"these bills have not been read yet: {', '.join(unread)}")
    return batch


def truths() -> dict[str, dict]:
    """file name -> what is really on that bill, for our synthetic bills."""
    out = {}
    for line in (REPO / "data" / "target" / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        for path in entry["image_paths"]:
            out[Path(path).name] = entry["truth"]
    return out


def choose(batch: Batch, wanted: dict[str, list[str]]) -> dict[str, tuple[dict, str]]:
    """role -> (bill, which kind of the role it is). A role that no bill fits is left out."""
    results = batch.results()

    def kind(role: str, bill: dict) -> str | None:
        eff = effective(results[bill["id"]], {})
        if role == "accepted":
            return "" if not eff.outstanding and not eff.problems else None
        if role == "total":
            options = (Reason.TOTAL_MISMATCH, Reason.WRONG_TAX_TYPE)
        elif role == "injection":
            options = (Reason.INJECTION_SUSPECTED, Reason.NOT_AN_INVOICE)
        else:
            doubtful = gstin_field(results[bill["id"]], eff)
            return "" if doubtful and not eff.problems else None
        return next((r.value for r in options if r in eff.open_problems), None)

    chosen: dict[str, tuple[dict, str]] = {}
    taken: set[str] = set()
    for role, names in wanted.items():
        named = [b for n in names for b in batch.bills if b["filename"] == n]
        others = [b for b in batch.bills if b not in named]
        # For "total" and "injection" the true kind of problem matters more than the listing.
        fitting = [(b, k) for b in named + others if b["id"] not in taken and (k := kind(role, b)) is not None]
        if role in ("total", "injection"):
            best = {"total": "total_mismatch", "injection": "injection_suspected"}[role]
            fitting.sort(key=lambda x: x[1] != best)
        if not fitting:
            print(f"WARNING: no bill in this batch fits the part '{role}'; that scene is left out")
            continue
        chosen[role] = fitting[0]
        taken.add(fitting[0][0]["id"])
        if fitting[0][0]["filename"] not in names:
            print(f"note: for '{role}' the build picked {fitting[0][0]['filename']} (not in the mapping)")
    return chosen


def gstin_field(result, eff) -> str | None:
    return next((n for n in ("supplier_gstin", "buyer_gstin")
                 if n in eff.open_fields and Reason.PASSES_DISAGREE in result.fields[n].reasons), None)


def locate(page: Path, texts: list[str]) -> tuple[float, float, float] | None:
    """The line of print holding one of ``texts``: (x, y) of its middle and its width, as
    fractions of the page, found by Tesseract. None if it is not there."""
    if not shutil.which("tesseract"):
        return None
    with tempfile.TemporaryDirectory() as folder:
        big = Path(folder) / "page.png"
        image = Image.open(page).convert("L")
        image.resize((image.width * 2, image.height * 2), Image.LANCZOS).save(big)
        width, height = image.width * 2, image.height * 2

        def words(mode: str) -> list[tuple[int, int, int, int, str]]:
            done = subprocess.run(["tesseract", str(big), "stdout", "--psm", mode, "tsv"], capture_output=True, text=True)
            rows = [r.split("\t") for r in done.stdout.splitlines()[1:]]
            return [(int(r[6]), int(r[7]), int(r[8]), int(r[9]), r[11]) for r in rows if len(r) == 12 and r[11].strip()]

        def clean(s: str) -> str:
            return re.sub(r"[^a-z0-9]", "", s.lower())

        # Sparse text finds figures in ruled tables that the ordinary layout analysis drops.
        for found in (words("11"), words("3")):
            for text in texts:
                scored = [(difflib.SequenceMatcher(None, clean(text), clean(w[4])).ratio(), w) for w in found]
                score, hit = max(scored, default=(0, None))
                if score < 0.75:
                    continue
                left, top, w, h, _ = hit
                right, middle = left + w, top + h / 2
                level = [x for x in found if abs(x[1] + x[3] / 2 - middle) < 0.6 * h]
                grown = True
                while grown:
                    grown = False
                    for x in level:
                        near = x[0] <= right + 2.5 * h and x[0] + x[2] >= left - 2.5 * h
                        if near and (x[0] < left or x[0] + x[2] > right):
                            left, right, grown = min(left, x[0]), max(right, x[0] + x[2]), True
                return (left + right) / 2 / width, middle / height, (right - left) / width
    return None


# --- The app -----------------------------------------------------------------------------------


class Server:
    def __init__(self, data: Path, log: Path, extra: tuple[str, ...] = ("--endpoint", NOWHERE)):
        self.command = [sys.executable, "-m", "app", "--data", str(data), "--port", str(PORT), *extra]
        self.log = log
        self.url = f"http://127.0.0.1:{PORT}"

    def __enter__(self):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", PORT)) == 0:
                raise SystemExit(f"something is already listening on port {PORT}")
        self.out = open(self.log, "w")
        self.process = subprocess.Popen(self.command, cwd=REPO, stdout=self.out, stderr=subprocess.STDOUT)
        for _ in range(150):
            if self.process.poll() is not None:
                break
            try:
                requests.get(self.url, timeout=1)
                return self
            except requests.ConnectionError:
                time.sleep(0.1)
        raise SystemExit(f"the app did not start; see {self.log}")

    def __exit__(self, *_):
        self.process.terminate()
        self.process.wait(timeout=10)
        self.out.close()


class Stage:
    """The browser page, the drawn cursor and the camera."""

    def __init__(self, browser, url: str, shots: Path, reviewer: str):
        self.context = browser.new_context(viewport={"width": VIEW[0], "height": VIEW[1]},
                                           device_scale_factor=SCALE, accept_downloads=True,
                                           reduced_motion="reduce")
        self.context.add_init_script(f"localStorage.setItem('reviewer', {json.dumps(reviewer)})")
        self.page = self.context.new_page()
        self.url, self.shots, self.count = url, shots, 0
        self.cam, self.cursor = FULL, (2200.0, 1300.0)
        self.base = ""
        self.items: list = []

    def shot(self) -> str:
        self.count += 1
        self.base = str(self.shots / f"app-{self.count:03d}.png")
        self.page.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        self.page.screenshot(path=self.base, caret="initial")
        return self.base

    def pic(self, **extra) -> Pic:
        return Pic(self.base, self.cam, self.cursor, **extra)

    def hold(self, weight: float = 1.0, **extra) -> None:
        self.items.append(hold(self.pic(**extra), weight))

    def flash(self, seconds: float, **extra) -> None:
        self.items.append(move(self.pic(**extra), round(seconds * FPS)))

    def take(self) -> list:
        items, self.items = self.items, []
        return items

    def camera(self, to: tuple[int, int, int], seconds: float = 0.7) -> None:
        start, n = self.cam, round(seconds * FPS)
        for i in range(1, n + 1):
            t = ease(i / n)
            self.cam = tuple(round(a + (b - a) * t) for a, b in zip(start, to))
            self.items.append(move(self.pic()))

    def point(self, locator, seconds: float = 0.6, at: tuple[float, float] = (0.5, 0.5)) -> None:
        box = locator.bounding_box()
        self.glide(box["x"] + box["width"] * at[0], box["y"] + box["height"] * at[1], seconds)

    def glide(self, x: float, y: float, seconds: float = 0.6) -> None:
        """Move the cursor to a place given in the page's own pixels."""
        to = (x * SCALE, y * SCALE)
        start, n = self.cursor, round(seconds * FPS)
        for i in range(1, n + 1):
            t = ease(i / n)
            self.cursor = tuple(a + (b - a) * t for a, b in zip(start, to))
            self.items.append(move(self.pic()))

    def click(self, locator, action=None, settle: int = 350, **point) -> None:
        self.point(locator, **point)
        for i in range(8):
            self.items.append(move(self.pic(ripple=i / 8)))
        (action or locator.click)()
        self.page.wait_for_timeout(settle)
        self.shot()

    def page_to(self, spot: tuple, most: float, seconds: float = 0.8) -> tuple[float, float]:
        """Zoom and pan the app's own page viewer so that a line on the bill fills the part of the
        viewer that the camera shows. ``spot`` is (x, y) or (x, y, width) as fractions of the page."""
        fx, fy, wide = (*spot, 0)[:3]
        self.page.wait_for_function("() => document.querySelector('#page').naturalWidth > 0")
        now = self.page.evaluate("""() => ({...view, nw: img.naturalWidth, nh: img.naturalHeight,
            w: stage.clientWidth, h: stage.clientHeight, left: stage.getBoundingClientRect().left, margin: MARGIN})""")
        fit = (now["w"] - 2 * now["margin"]) / now["nw"]
        seen_from = max(self.cam[0] / SCALE, now["left"])
        seen = now["left"] + now["w"] - seen_from
        zoom = min(most, 0.9 * seen / (wide * now["nw"] * fit)) if wide else most
        scale = fit * max(1.0, zoom)
        px = seen_from - now["left"] + seen / 2
        x, y = px - fx * now["nw"] * scale, now["h"] * 0.45 - fy * now["nh"] * scale
        # Do not pull the page off the viewer: keep its edges outside where it is wider than the view.
        width = now["nw"] * scale
        wanted = (x, y)
        x = min(seen_from - now["left"] + now["margin"], max(now["w"] - width - now["margin"], x))
        y = min(now["margin"], y)
        n = 12
        for i in range(1, n + 1):
            t = ease(i / n)
            self.page.evaluate("v => { Object.assign(view, v); place(); }", {
                "scale": now["scale"] * (scale / now["scale"]) ** t,
                "x": now["x"] + (x - now["x"]) * t, "y": now["y"] + (y - now["y"]) * t})
            self.shot()
            self.items.append(move(self.pic(), max(1, round(seconds * FPS / n))))
        top = self.page.evaluate("() => stage.getBoundingClientRect().top")
        # Where the line now is on the screen.
        return (now["left"] + px + x - wanted[0], top + y + fy * now["nh"] * scale)


# --- The scenes --------------------------------------------------------------------------------


class Demo:
    def __init__(self, stage: Stage, batch: Batch, chosen: dict, spots: dict):
        self.s, self.batch, self.chosen, self.spots = stage, batch, chosen, spots
        self.page = stage.page
        self.results = batch.results()
        self.truth = truths()
        self.api = f"{stage.url}/api/batches/{batch.id}"
        self.read, self.seconds_in = len(batch.bills), 0
        self.listing = requests.get(self.api, timeout=10).text

    # --- replaying the upload and the reading --------------------------------

    def _list(self, route):
        if route.request.method == "POST":
            return route.fulfill(json={"id": self.batch.id, "skipped": []})
        return route.fulfill(json={"batches": [], "demo": False})

    def _batch(self, route):
        # Not route.fetch(): it lets the page's next refresh in while this one is still being answered.
        data = json.loads(self.listing)
        for number, row in enumerate(data["bills"]):
            if number < self.read:
                continue
            busy = number == self.read
            data["bills"][number] = {"id": row["id"], "filename": row["filename"],
                                     "state": "reading" if busy else "waiting"} | (
                                         {"seconds": self.seconds_in} if busy else {})
        route.fulfill(json=data)

    def _bill(self, route):
        bill_id = route.request.url.rsplit("/", 1)[-1]
        number = next(i for i, b in enumerate(self.batch.bills) if b["id"] == bill_id)
        if number < self.read:
            return route.fallback()
        pages = len(self.batch.pages(bill_id)) if number == self.read else 0
        route.fulfill(json={"id": bill_id, "filename": self.batch.bills[number]["filename"],
                            "pages": pages, "read": False})

    def replaying(self, on: bool) -> None:
        patterns = ((re.compile(r"/api/batches$"), self._list),
                    (re.compile(rf"/api/batches/{self.batch.id}$"), self._batch),
                    (re.compile(rf"/api/batches/{self.batch.id}/bills/\d+$"), self._bill))
        for pattern, handler in patterns:
            if on:
                self.page.route(pattern, handler)
            else:
                self.page.unroute(pattern, handler)

    # --- scenes ---------------------------------------------------------------

    def start(self, files: list[Path]) -> list:
        s, page = self.s, self.page
        self.replaying(True)
        self.read = 0
        page.goto(s.url)
        page.wait_for_selector("#name")
        page.evaluate("document.activeElement.blur()")
        s.shot()
        s.camera((960, 0, 1920), 0.6)
        s.click(page.locator("#name"))
        name = self.batch.name
        for end in range(2, len(name) + 2, 2):
            page.fill("#name", name[:end])
            s.shot()
            s.flash(0.07)
        s.camera((600, 0, 2640), 0.4)
        choose_button = page.locator("label.button", has_text="Choose files")
        s.click(choose_button, action=lambda: page.set_input_files("#files", [str(f) for f in files]))
        s.hold(0.6)
        s.camera(FULL, 0.5)
        s.click(page.locator("#new-batch button[type=submit]"), settle=900)
        s.hold(0.6)
        return s.take()

    def reading(self) -> list:
        s, page = self.s, self.page
        s.cursor = (2500.0, 1500.0)
        total = len(self.batch.bills)
        for number, bill in enumerate(self.batch.bills):
            real = self.results[bill["id"]].seconds
            for part in (0.35, 0.8):
                self.read, self.seconds_in = number, round(real * part)
                page.evaluate("refresh()")
                page.wait_for_timeout(120)
                s.shot()
                s.hold(1.0, note=f"Sped up: replay of a recorded read, bill {number + 1} of {total}")
        self.read = total
        page.evaluate("refresh()")
        page.wait_for_timeout(300)
        s.shot()
        s.hold(2.0, note=f"All {total} bills read")
        return s.take()

    def finished_reading(self) -> None:
        self.read = len(self.batch.bills)
        self.replaying(False)
        self.page.goto(f"{self.s.url}/#{self.batch.id}")
        self.page.reload()
        self.page.wait_for_selector("#bills button")
        self.page.wait_for_timeout(600)

    def _open(self, role: str) -> tuple[dict, object]:
        s = self.s
        bill, _ = self.chosen[role]
        s.cam = FULL
        s.shot()
        button = self.page.locator(f'#bills button[data-bill="{bill["id"]}"]')
        button.scroll_into_view_if_needed()
        s.shot()
        s.click(button, seconds=0.7)
        s.camera(RIGHT)
        return bill, self.results[bill["id"]]

    def _spot(self, bill: dict, texts: list[str], fallback: tuple[float, float]) -> tuple:
        if bill["filename"] in self.spots:
            return self.spots[bill["filename"]]
        found = locate(self.batch.pages(bill["id"])[0], texts)
        if not found:
            print(f"note: could not find {texts[0]!r} on {bill['filename']}; set SPOTS in the storyboard")
        return found or fallback

    def accepted(self) -> list:
        s, page = self.s, self.page
        bill, result = self._open("accepted")
        s.hold(1.0)
        summary = page.locator("#panel summary", has_text="Accepted fields")
        s.click(summary)
        s.hold(1.2)
        height = page.evaluate("() => { const p = document.querySelector('#panel'); "
                               "return p.querySelector('details').scrollHeight - p.clientHeight + 90 }")
        self._scroll(max(0, height))
        s.camera(LOW, 0.6)
        s.hold(1.2)
        lines = page.locator("#panel summary", has_text="Line items")
        s.click(lines)
        self._scroll(page.evaluate("() => { const p = document.querySelector('#panel'); "
                                   "return p.scrollHeight - p.clientHeight }"))
        s.hold(1.5)
        return s.take()

    def _scroll(self, to: float) -> None:
        start = self.page.evaluate("() => document.querySelector('#panel').scrollTop")
        for i in range(1, 13):
            self.page.evaluate("y => document.querySelector('#panel').scrollTop = y", start + (to - start) * ease(i / 12))
            self.s.shot()
            self.s.flash(0.09)

    def total(self) -> list:
        s, page = self.s, self.page
        bill, result = self._open("total")
        value = result.fields["invoice_total"].raw or ""
        spot = self._spot(bill, [re.sub(r"[^\d,.]", "", value) or "total"], (0.75, 0.6))
        s.point(page.locator("#panel .card p").first, at=(0.85, 1.1))
        s.page_to(spot, most=1.5)    # the figures and their labels
        s.hold(3.0)
        s.click(page.locator("#panel .card button", has_text="Leave bill out").first, settle=600)
        s.camera(FULL, 0.5)
        s.point(page.locator(f'#bills button[data-bill="{bill["id"]}"]'), at=(0.75, 0.7))
        s.hold(1.2)
        return s.take()

    def injection(self) -> list:
        s, page = self.s, self.page
        bill, result = self._open("injection")
        kind = self.chosen["injection"][1]
        texts = ["approve", "verified", "ignore", "software"] if kind == "injection_suspected" else ["invoice"]
        spot = self._spot(bill, texts, (0.5, 0.75))
        s.hold(0.8)
        x, y = s.page_to(spot, most=2.4, seconds=1.0)
        s.glide(x, y + 30)
        s.hold(2.0)
        s.point(page.locator("#panel .card p").first, at=(0.93, 0.7))
        s.hold(3.0)
        return s.take()

    def gstin(self) -> list:
        s, page = self.s, self.page
        bill, result = self._open("gstin")
        name = gstin_field(result, effective(result, {}))
        truth = self.truth.get(bill["filename"], {}).get(name, {}).get("raw")
        field = page.locator(f'#panel input[data-field="{name}"]')
        shown = field.input_value()
        right = truth or shown
        s.point(field, at=(0.1, -0.9))
        s.hold(1.0)
        spot = self._spot(bill, [right, shown or right], (0.3, 0.2))
        s.page_to(spot, most=2.4, seconds=1.0)
        s.hold(3.0)
        s.click(field, at=(0.95, 0.5))
        if FIELDS[name].normalise(shown) != FIELDS[name].normalise(right):
            field.select_text()
            for end in range(3, len(right) + 3, 3):
                field.fill(right[:end])
                s.shot()
                s.flash(0.12)
        s.hold(0.5)
        s.flash(0.6, badge="Enter \u23ce")
        field.press("Enter")
        page.wait_for_timeout(700)
        s.shot()
        s.flash(0.4, badge="Enter \u23ce")
        s.camera(FULL)
        s.hold(1.5)
        return s.take()

    # --- off camera ------------------------------------------------------------

    def settle(self) -> int:
        """Decide everything still open, as a person with the page in front of them would: the
        printed value where we know it. Returns how many decisions that took."""
        taken = 0
        for bill in self.batch.bills:
            for _ in range(60):
                result = self.batch.results()[bill["id"]]
                eff = effective(result, self.batch.decisions().get(bill["id"], {}))
                if not eff.outstanding:
                    break
                if eff.open_problems:
                    body = {"target": f"problem:{eff.open_problems[0].value}", "action": "as_printed"}
                elif eff.open_fields:
                    name = eff.open_fields[0]
                    body = {"target": f"field:{name}"} | self._answer(bill, result, name)
                elif eff.lines_open:
                    body = {"target": "lines", "action": "confirm"}
                else:
                    body = {"target": "bill", "action": "confirm"}
                response = requests.post(f"{self.api}/bills/{bill['id']}/decide", json=body | {"by": "Reviewer 1"},
                                         headers={"X-Bahi": "1"}, timeout=10)
                response.raise_for_status()
                taken += 1
            else:
                raise RuntimeError(f"could not settle {bill['filename']}")
        return taken

    def _answer(self, bill: dict, result, name: str) -> dict:
        field, known = result.fields[name], self.truth.get(bill["filename"])
        spec = FIELDS[name]
        if known is None:
            return {"action": "confirm"} if field.value is not None else {"action": "absent"}
        raw = (known.get(name) or {}).get("raw")
        want = spec.normalise(raw) if raw else None
        if want is None:
            return {"action": "absent"}
        have = spec.normalise(field.raw) if field.raw else field.value
        return {"action": "confirm"} if field.value is not None and have == want else {"action": "set", "value": raw}

    def export(self, saved: Path) -> list:
        s, page = self.s, self.page
        self.settle()
        page.goto(f"{s.url}/#{self.batch.id}")
        page.reload()
        page.wait_for_selector("#bills button")
        page.wait_for_timeout(600)
        s.cam, s.cursor = FULL, (2400.0, 1100.0)
        s.shot()
        off = "Remaining checks were completed off camera"
        s.flash(1.5, note=off)
        s.click(page.locator("#tab-export"), settle=700)
        s.hold(0.8, note=off)
        s.camera((0, 0, 2400), 0.8)
        s.hold(1.5)
        width = page.evaluate("() => { const b = document.querySelector('.scroll'); "
                              "return b.scrollWidth - b.clientWidth }")
        if width > 0:
            for i in range(1, 21):
                page.evaluate("x => document.querySelector('.scroll').scrollLeft = x", width * ease(i / 20))
                s.shot()
                s.flash(0.07)
            s.camera((1440, 0, 2400), 0.6)
            s.hold(1.5)
        else:
            s.camera((1440, 0, 2400), 0.6)
        button = page.locator("#get-register")

        def download():
            with page.expect_download() as waiting:
                button.click()
            self.saved_name = waiting.value.suggested_filename
            waiting.value.save_as(saved)

        s.click(button, action=download)
        s.hold(1.5, note=f"Saved: {self.saved_name}")
        return s.take()
