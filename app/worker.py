"""Read bills one at a time, in the background.

The model handles one page at a time, so there is one worker thread. If the model
server cannot be reached the queue pauses and nothing is marked as read.
"""

from __future__ import annotations

import io
import logging
import threading
import time
from collections import deque
from pathlib import Path

import requests
from PIL import Image, ImageOps

from bahi import pipeline
from bahi.client import CallTag, PatramClient, PatramError, UnnamedBuild
from bahi.extract import right_way_up
from bahi.schemas import FIELD_NAMES, BillResult, FieldResult, Reason, Status
from bahi.verify import decide

from .orders import orders_an_ai
from .store import Batch

log = logging.getLogger(__name__)


class ServerDown(Exception):
    pass


def upright(data: bytes) -> bytes:
    """Apply a photo's EXIF rotation, so the model sees the page the way the person does."""
    image = Image.open(io.BytesIO(data))
    if image.getexif().get(0x0112, 1) == 1:
        return data
    buf = io.BytesIO()
    ImageOps.exif_transpose(image).convert("RGB").save(buf, "PNG")
    return buf.getvalue()


def load(batch: Batch, bill: dict) -> list[bytes]:
    """Page images of an uploaded bill. ValueError says what is wrong with the file."""
    try:
        return [upright(p) for source in batch.sources(bill) for p in pipeline.load_pages(source)]
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"It may be damaged ({type(exc).__name__}).") from exc


class Listener:
    """Passes every question on, and keeps the sentences that the model quoted as instructions."""

    def __init__(self, client):
        self.client, self.quoted = client, ""

    def read(self, pages, prompt, max_tokens, tag):
        answer = self.client.read(pages, prompt, max_tokens, tag)
        if tag.pass_id == "p2.instructions":
            self.quoted = answer.text
        return answer

    def __getattr__(self, name: str):
        return getattr(self.client, name)


class PatramReader:
    """Reads a bill with the real pipeline."""

    def __init__(self, endpoint: str, model_id: str | None, cache_dir: Path):
        self.endpoint, self.model_id, self.cache_dir, self._client = endpoint, model_id, cache_dir, None

    def _ask(self, bill_id: str):
        return lambda tag, pages, prompt, limit: self._client.read(pages, prompt, limit, CallTag("demo", bill_id, tag))

    def _connect(self, model_id: str | None) -> PatramClient:
        try:
            return PatramClient(self.endpoint, model_id=model_id, cache_dir=self.cache_dir)
        except UnnamedBuild:    # the official server; keep its answers apart from any other server's
            return self._connect(f"patram at {self.endpoint}")

    def read(self, batch: Batch, bill: dict) -> tuple[BillResult, dict]:
        images = load(batch, bill)
        batch.save_pages(bill["id"], images)    # first, so that a bill we fail to read can still be typed in
        try:
            if self._client is None:    # asks the server for its model name
                self._client = self._connect(self.model_id)
            turned = right_way_up(self._ask(bill["id"]), images)
            if turned != images:    # a person needs it upright too
                images = turned
                batch.save_pages(bill["id"], images)
            heard = Listener(self._client)
            result, extraction = pipeline.run_bill(heard, bill["id"], "demo", images)
            if Reason.INJECTION_SUSPECTED not in extraction.notices and orders_an_ai(heard.quoted):
                extraction.notices.append(Reason.INJECTION_SUSPECTED)       # in the app only: see app/orders.py
                result = decide(extraction)
        except requests.RequestException as exc:
            raise ServerDown from exc
        except PatramError as exc:
            if isinstance(exc.__cause__, requests.ConnectionError):
                raise ServerDown from exc
            raise
        readings = {n: [[r.pass_id, r.state, r.raw] for r in rs] for n, rs in extraction.readings.items()}
        return result, readings


def unread(bill: dict, message: str) -> BillResult:
    """A bill that could not be read still has to be typed in or left out."""
    fields = {n: FieldResult(None, Status.ABSTAIN, [Reason.PARSE_FAILED]) for n in FIELD_NAMES}
    return BillResult(bill["id"], "demo", "bahi", "", fields, lines_status=Status.ABSTAIN,
                      bill_status=Status.ABSTAIN, errors=[message])


class Worker:
    def __init__(self, reader):
        self.reader = reader
        self.down: str | None = None    # message for the screen while paused
        self._queue: deque[tuple[Batch, dict]] = deque()
        self._current: tuple[str, str, float] | None = None
        self._wake = threading.Condition()

    def add(self, batch: Batch) -> None:
        """Queue every bill of the batch that has no result yet."""
        done = batch.results()
        with self._wake:
            queued = {(b.id, bill["id"]) for b, bill in self._queue}
            if self._current:
                queued.add(self._current[:2])
            self._queue.extend((batch, bill) for bill in batch.bills
                               if bill["id"] not in done and (batch.id, bill["id"]) not in queued)
            self._wake.notify()

    def queued(self, batch_id: str, bill_id: str) -> bool:
        with self._wake:
            return any((b.id, bill["id"]) == (batch_id, bill_id) for b, bill in self._queue)

    def again(self, batch: Batch, bill: dict) -> None:
        """Read a bill that failed once more. The newer result replaces the older."""
        if not self.queued(batch.id, bill["id"]):
            with self._wake:
                self._queue.appendleft((batch, bill))
                self._wake.notify()

    def resume(self) -> None:
        with self._wake:
            self.down = None
            self._wake.notify()

    def reading(self) -> tuple[str, str, float] | None:
        """(batch id, bill id, seconds so far) for the bill being read."""
        current = self._current
        return current and (current[0], current[1], time.monotonic() - current[2])

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        while True:
            with self._wake:
                self._wake.wait_for(lambda: self._queue and not self.down)
            self.step()

    def step(self) -> bool:
        """Read the next bill. False when there is nothing to do or the server is down."""
        with self._wake:
            if not self._queue or self.down:
                return False
            batch, bill = self._queue.popleft()
            started = time.monotonic()
            self._current = (batch.id, bill["id"], started)
        try:
            result, readings = self.reader.read(batch, bill)
            result.seconds = round(time.monotonic() - started, 1)
            batch.add_result(result, readings)
        except ServerDown:
            with self._wake:
                self._queue.appendleft((batch, bill))
                self.down = (f"The model server at {self.reader.endpoint} is not running. "
                             "Start it, then choose Try again. No bill has been lost.")
        except Exception as exc:    # one bad file must not stop the other bills
            log.exception("could not read bill %s", bill["id"])
            why = str(exc) if isinstance(exc, ValueError) else f"{type(exc).__name__}: {exc}"
            batch.add_result(unread(bill, f"This file could not be read. {why}".replace(str(batch.folder), "batch")), {})
        finally:
            self._current = None
        return True
