"""The only way this project talks to Patram.

``PatramClient`` sends one page and one prompt to any OpenAI-compatible endpoint:
our local MLX server or the official vLLM server. Answers are cached on disk by
content, so the same question is never paid for twice.

``Recorder`` copies the answers a final run used into ``results/raw``.
``ReplayClient`` rebuilds a run from those files with no model at all.
"""

from __future__ import annotations

import base64
import fcntl
import hashlib
import json
import math
import re
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import requests

REPO = Path(__file__).resolve().parents[1]
DEFAULT_CACHE = REPO / ".callcache"
RAW_DIR = REPO / "results" / "raw"


class PatramError(RuntimeError):
    """The endpoint refused or failed. The page was not read."""


class UnnamedBuild(PatramError):
    """The server does not say which weights and precision it runs."""


class ReplayMiss(PatramError):
    """The recorded run has no answer for this call."""


@dataclass(frozen=True)
class CallTag:
    """Names a call independently of image bytes, so a replay finds it on any platform."""
    corpus: str      # dev | test | cord | fatura | demo
    doc_id: str
    pass_id: str     # unique within the document, e.g. "p1", "p2.top", "p3.invoice_total"


@dataclass
class Token:
    token: str
    logprob: float


@dataclass
class Response:
    text: str
    latency_s: float                 # time the model worked on this call; excludes waiting in a queue
    prompt_tokens: int
    completion_tokens: int
    finish_reason: str               # "stop", or "length" when the answer was cut off
    tokens: list[Token] | None       # None when the endpoint gives no log probabilities
    cached: bool = False
    timing: dict | None = None       # local server only: prefill, decode, queue, prefix reuse

    def span_confidence(self, start: int, end: int) -> float | None:
        """Lowest token probability over text[start:end]. None if unavailable."""
        if not self.tokens:
            return None
        pos, low = 0, None
        for t in self.tokens:
            nxt = pos + len(t.token)
            if nxt > start and pos < end and t.token.strip():
                p = math.exp(min(0.0, t.logprob))
                low = p if low is None else min(low, p)
            pos = nxt
            if pos >= end:
                break
        return low


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", name)


def _append(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def _response(record: dict, cached: bool) -> Response:
    r = dict(record["response"])
    r["tokens"] = [Token(*t) for t in r["tokens"]] if r["tokens"] is not None else None
    r["cached"] = cached
    return Response(**r)


class PatramClient:
    def __init__(self, endpoint: str = "http://127.0.0.1:8077/v1", model: str | None = None,
                 model_id: str | None = None, cache_dir: Path | str = DEFAULT_CACHE,
                 recorder: Recorder | None = None, timeout_s: float = 3600, api_key: str | None = None):
        """``model`` is the name the endpoint expects. ``model_id`` names weights and
        precision in our results; set it when the endpoint's name does not (the
        official server calls every build "patram")."""
        self.endpoint = endpoint.rstrip("/")
        self.http = requests.Session()
        if api_key:
            self.http.headers["Authorization"] = f"Bearer {api_key}"
        self.timeout_s = timeout_s
        self.model = model or self._only_model()
        self.model_id = model_id or self.model
        if self.model_id.lower() == "patram":
            raise UnnamedBuild('the server calls its model "patram", which does not say which weights and precision '
                               "it runs. Name them, or answers from two builds would share one cache: "
                               "--model-id patram1.5-7b-bf16-vllm")
        self.recorder = recorder
        self.cache_path = Path(cache_dir) / f"{_safe(self.model_id)}.jsonl"
        self._cache: dict[str, dict] = {}
        self._offset = 0
        self._lock = threading.Lock()

    def _only_model(self) -> str:
        data = self.http.get(f"{self.endpoint}/models", timeout=30).json()["data"]
        if len(data) != 1:
            raise PatramError(f"endpoint serves {len(data)} models; pass --model")
        return data[0]["id"]

    def _lookup(self, key: str) -> dict | None:
        """Other processes append to the same file, so read what is new first."""
        with self._lock:
            if key not in self._cache and self.cache_path.exists():
                with open(self.cache_path, "rb") as fh:
                    fh.seek(self._offset)
                    for line in fh:
                        if not line.endswith(b"\n"):
                            break
                        self._offset += len(line)
                        rec = json.loads(line)
                        self._cache[rec["key"]] = rec
            return self._cache.get(key)

    def read(self, images: list[bytes], prompt: str, max_tokens: int, tag: CallTag) -> Response:
        """Ask Patram one question about one or more PNG or JPEG images. Greedy, always."""
        image_shas = [_sha(b) for b in images]
        key = _sha(json.dumps([self.model_id, image_shas, prompt, max_tokens]).encode())
        record = self._lookup(key)
        cached = record is not None
        if record is None:
            record = {"key": key, "model_id": self.model_id, "images": image_shas, "prompt": prompt,
                      "max_tokens": max_tokens, "response": asdict(self._call(images, prompt, max_tokens))}
            record["response"].pop("cached")
            record["response"]["tokens"] = (
                [[t["token"], t["logprob"]] for t in record["response"]["tokens"]]
                if record["response"]["tokens"] is not None else None)
            _append(self.cache_path, record)
        if self.recorder:
            self.recorder.add(tag, record)
        return _response(record, cached)

    def _call(self, images: list[bytes], prompt: str, max_tokens: int) -> Response:
        content = [{"type": "image_url", "image_url": {"url": f"data:image/{_kind(b)};base64,{base64.b64encode(b).decode()}"}}
                   for b in images]
        content.append({"type": "text", "text": prompt})
        body = {"model": self.model, "messages": [{"role": "user", "content": content}],
                "max_tokens": max_tokens, "temperature": 0, "logprobs": True}
        started = time.monotonic()
        for attempt in range(3):
            try:
                resp = self.http.post(f"{self.endpoint}/chat/completions", json=body, timeout=self.timeout_s)
            except requests.ConnectionError as exc:
                if attempt == 2:
                    raise PatramError(f"cannot reach {self.endpoint}: {exc}") from exc
                time.sleep(2 * (attempt + 1))
                continue
            if resp.status_code == 400 and "logprobs" in body and "logprob" in resp.text:
                body.pop("logprobs")   # this endpoint does not offer them; the policy copes
                continue
            if resp.status_code != 200:
                raise PatramError(f"HTTP {resp.status_code}: {resp.text[:300]}")
            break
        wall = time.monotonic() - started
        data = resp.json()
        choice = data["choices"][0]
        lp = (choice.get("logprobs") or {}).get("content")
        timing = data.get("bahi_timing")
        return Response(
            text=choice["message"]["content"] or "",
            latency_s=round(timing["service_s"] if timing else wall, 4),
            prompt_tokens=data["usage"]["prompt_tokens"],
            completion_tokens=data["usage"]["completion_tokens"],
            finish_reason=choice.get("finish_reason") or "stop",
            tokens=[Token(t["token"], round(t["logprob"], 5)) for t in lp] if lp is not None else None,
            timing=timing,
        )


def _kind(data: bytes) -> str:
    return "png" if data[:4] == b"\x89PNG" else "jpeg"


def raw_path(model_id: str, corpus: str, root: Path | str = RAW_DIR) -> Path:
    return Path(root) / _safe(model_id) / f"{_safe(corpus)}.jsonl"


class Recorder:
    """Writes the calls used by a run to results/raw/<model_id>/<corpus>.jsonl.

    One line per call, in the order the run first made it. Token probabilities
    are kept because the decision layer uses them."""

    def __init__(self, root: Path | str = RAW_DIR):
        self.root = Path(root)
        self._records: dict[Path, dict[tuple[str, str], dict]] = {}

    def add(self, tag: CallTag, record: dict) -> None:
        path = raw_path(record["model_id"], tag.corpus, self.root)
        slim = {k: record[k] for k in ("model_id", "images", "max_tokens", "prompt", "response")}
        self._records.setdefault(path, {})[(tag.doc_id, tag.pass_id)] = asdict(tag) | slim

    def write(self) -> list[Path]:
        for path, records in self._records.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                for rec in records.values():
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return list(self._records)


class ReplayClient:
    """Same interface as PatramClient, answered from committed files.

    Looks up by document and pass, then insists that the prompt is the one that
    was recorded: a changed prompt must fail loudly, not replay a stale answer."""

    def __init__(self, model_id: str, root: Path | str = RAW_DIR):
        self.model_id = self.model = model_id
        self.root = Path(root)
        self._loaded: dict[str, dict[tuple[str, str], dict]] = {}

    def _corpus(self, corpus: str) -> dict[tuple[str, str], dict]:
        if corpus not in self._loaded:
            path = raw_path(self.model_id, corpus, self.root)
            if not path.exists():
                raise ReplayMiss(f"no recorded run at {path}")
            with open(path, encoding="utf-8") as fh:
                recs = [json.loads(line) for line in fh if line.strip()]
            self._loaded[corpus] = {(r["doc_id"], r["pass_id"]): r for r in recs}
        return self._loaded[corpus]

    def read(self, images: list[bytes], prompt: str, max_tokens: int, tag: CallTag) -> Response:
        rec = self._corpus(tag.corpus).get((tag.doc_id, tag.pass_id))
        if rec is None:
            raise ReplayMiss(f"{tag} was not recorded")
        if rec["prompt"] != prompt or rec["max_tokens"] != max_tokens:
            raise ReplayMiss(f"{tag}: the prompt or token limit has changed since the recorded run")
        return _response(rec, cached=True)
