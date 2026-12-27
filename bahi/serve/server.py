"""Local OpenAI-compatible server for the MLX build of Patram 1.5.

One process, one model, one request at a time. The third-party runtime under
``models/`` is imported unmodified; this file adds HTTP, a queue, token log
probabilities, timings, and reuse of the image prefix between prompts that ask
about the same page.

    uv run --extra serve python -m bahi.serve --model-dir models/Patram1.5-7B-mlx-4bit
"""

from __future__ import annotations

import base64
import gc
import hashlib
import io
import json
import os
import queue
import socket
import sys
import threading
import time
import traceback
from collections import OrderedDict
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MAX_BODY = 64 * 1024 * 1024


class BadRequest(ValueError):
    pass


@dataclass
class Job:
    body: dict
    queued_at: float = field(default_factory=time.monotonic)
    done: threading.Event = field(default_factory=threading.Event)
    result: dict | None = None
    error: tuple[int, str] | None = None


def parse_messages(body: dict) -> tuple[str, list[bytes]]:
    """Accept exactly one user turn: any number of data-URL images plus text."""
    messages = body.get("messages") or []
    if len(messages) != 1 or messages[0].get("role") != "user":
        raise BadRequest("send exactly one user message (the chat template has no system role)")
    content = messages[0].get("content")
    if isinstance(content, str):
        return content, []
    texts, images = [], []
    for part in content or []:
        if part.get("type") == "text":
            texts.append(part["text"])
        elif part.get("type") == "image_url":
            url = part["image_url"]["url"] if isinstance(part["image_url"], dict) else part["image_url"]
            if not url.startswith("data:image/") or ";base64," not in url:
                raise BadRequest("images must be base64 data URLs")
            images.append(base64.b64decode(url.split(",", 1)[1], validate=True))
        else:
            raise BadRequest(f"unsupported content type {part.get('type')!r}")
    return " ".join(texts), images


class Engine:
    """Owns the model. Every method runs on the one thread that created it."""

    def __init__(self, model_dir: Path, prefix_slots: int = 2, runtime_dir: Path | None = None):
        started = time.monotonic()
        os.environ.setdefault("PATRAM_RUNTIME_DIR", str(REPO / ".patram-runtime"))
        sys.path.insert(0, str(runtime_dir or model_dir))   # the official weights come without the MLX runtime
        sys.dont_write_bytecode = True
        import mlx.core as mx
        import patram_mlx

        self.mx, self.rt = mx, patram_mlx
        self.model = patram_mlx.PatramMLX(model_dir)
        self.processor = patram_mlx.load_processor(model_dir)
        mx.eval(self.model.w)
        cfg = json.loads((model_dir / "generation_config.json").read_text())
        eos = cfg["eos_token_id"]
        self.eos = set(eos if isinstance(eos, list) else [eos])
        self.prefix_slots = prefix_slots
        self.prefixes: OrderedDict[str, tuple[int, list[dict]]] = OrderedDict()
        self.load_s = time.monotonic() - started

    def _prepare(self, prompt: str, images: list[bytes]):
        from PIL import Image

        content = [{"type": "image"} for _ in images] + [{"type": "text", "text": prompt}]
        text = self.processor.tokenizer.apply_chat_template(
            [{"role": "user", "content": content}], tokenize=False, add_generation_prompt=True
        )
        kwargs = {}
        if images:
            kwargs["images"] = [Image.open(io.BytesIO(b)).convert("RGB") for b in images]
        return self.processor(text=text, return_tensors="pt", **kwargs)

    def _prefill(self, inputs, images: list[bytes]):
        """Run the prompt. The image tokens come first in Patram's template, so
        their attention state can be reused by the next prompt on the same page."""
        mx = self.mx
        full = self.rt.mlx_inputs(inputs)
        if not images or self.prefix_slots <= 0:
            logits, cache = self.model.forward(**full)
            return logits, cache, False
        types = inputs["token_type_ids"][0].numpy()
        cut = int(types.nonzero()[0].max()) + 1
        ids = full["ids"]
        h = hashlib.sha256(inputs["input_ids"][0, :cut].numpy().tobytes())
        for b in images:
            h.update(hashlib.sha256(b).digest())
        key = h.hexdigest()
        hit = key in self.prefixes
        if hit:
            self.prefixes.move_to_end(key)
            snapshot = self.prefixes[key]
        else:
            _, cache = self.model.forward(
                ids[:, :cut], pixels=full["pixels"], pooling=full["pooling"],
                token_types=full["token_types"][:, :cut],
            )
            mx.eval([[s["keys"], s["values"]] for s in cache])
            snapshot = [dict(s) for s in cache]
            self.prefixes[key] = snapshot
            while len(self.prefixes) > self.prefix_slots:
                self.prefixes.popitem(last=False)
        logits, cache = self.model.forward(ids[:, cut:], cache=[dict(s) for s in snapshot])
        return logits, cache, hit

    def generate(self, prompt: str, images: list[bytes], max_tokens: int) -> dict:
        mx = self.mx
        t0 = time.monotonic()
        inputs = self._prepare(prompt, images)
        n_prompt = int(inputs["input_ids"].shape[1])
        if n_prompt >= 32768:
            raise BadRequest(f"prompt has {n_prompt} tokens; the context limit is 32768")
        limit = min(max_tokens, 32768 - n_prompt)
        t1 = time.monotonic()
        logits, cache, hit = self._prefill(inputs, images)
        tokens, logprobs, margins, reason = [], [], [], "length"
        t2 = None
        for _ in range(limit):
            row = logits[0, -1].astype(mx.float32)
            top = mx.sort(row)[-2:]
            stats = mx.stack([mx.argmax(row).astype(mx.float32), top[1] - mx.logsumexp(row), top[1] - top[0]])
            mx.eval(stats, cache)
            best, lp, margin = stats.tolist()
            if t2 is None:
                t2 = time.monotonic()
            token = int(best)
            if token in self.eos:
                reason = "stop"
                break
            tokens.append(token)
            logprobs.append(lp)
            margins.append(margin)
            logits, cache = self.model.forward(mx.array([[token]]), cache=cache)
        t3 = time.monotonic()
        decode = self.processor.tokenizer.decode
        text = decode(tokens, skip_special_tokens=True, clean_up_tokenization_spaces=False)
        pieces = [decode([t], skip_special_tokens=True, clean_up_tokenization_spaces=False) for t in tokens]
        return {
            "text": text,
            "finish_reason": reason,
            "prompt_tokens": n_prompt,
            "completion_tokens": len(tokens),
            "logprobs": [
                {"token": p, "logprob": round(lp, 5), "margin": round(m, 4)}
                for p, lp, m in zip(pieces, logprobs, margins)
            ],
            "timing": {
                "preprocess_s": round(t1 - t0, 4),
                "prefill_s": round((t2 or t3) - t1, 4),
                "decode_s": round(t3 - (t2 or t3), 4),
                "service_s": round(t3 - t0, 4),
                "prefix_cached": hit,
            },
        }


def make_handler(jobs: "queue.Queue[Job]", info: dict):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def _send(self, code: int, payload: dict):
            data = json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path.rstrip("/") == "/v1/models":
                self._send(200, {"object": "list", "data": [{"id": info["name"], "object": "model"}]})
            elif self.path == "/health":
                self._send(200, {**info, "queued": jobs.qsize(), "memory": info["memory"]()} | {"ok": True})
            else:
                self._send(404, {"error": {"message": "not found"}})

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            if self.path != "/v1/chat/completions":
                return self._send(404, {"error": {"message": "not found"}})
            if length > MAX_BODY:
                self.close_connection = True
                return self._send(413, {"error": {"message": "request too large"}})
            try:
                body = json.loads(self.rfile.read(length))
            except ValueError as exc:
                return self._send(400, {"error": {"message": f"bad JSON: {exc}"}})
            if body.get("stream"):
                return self._send(400, {"error": {"message": "streaming is not supported"}})
            job = Job(body)
            jobs.put(job)
            job.done.wait()
            if job.error:
                return self._send(job.error[0], {"error": {"message": job.error[1]}})
            self._send(200, job.result)

    return Handler


def serve(model_dir: Path, name: str, host: str, port: int, prefix_slots: int, log_path: Path | None,
          runtime_dir: Path | None = None):
    model_dir = model_dir.resolve()
    with socket.socket() as probe:  # fail before the slow load, not after it
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind((host, port))
    if log_path:
        log_path.parent.mkdir(parents=True, exist_ok=True)
    engine = Engine(model_dir, prefix_slots, runtime_dir.resolve() if runtime_dir else None)
    mx = engine.mx
    jobs: queue.Queue[Job] = queue.Queue()
    info = {
        "name": name,
        "model_dir": model_dir.name,
        "bits": engine.model.bits or 16,
        "load_s": round(engine.load_s, 3),
        "prefix_slots": prefix_slots,
        "memory": lambda: {"peak_bytes": mx.get_peak_memory(), "active_bytes": mx.get_active_memory()},
    }
    httpd = ThreadingHTTPServer((host, port), make_handler(jobs, info))
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    print(f"ready: {name} on http://{host}:{port}/v1 (loaded in {engine.load_s:.1f} s)", flush=True)
    log = log_path.open("a") if log_path else None
    n = 0
    # The model stays on this thread; HTTP threads only wait on their job.
    while True:
        job = jobs.get()
        started = time.monotonic()
        try:
            temperature = job.body.get("temperature", 0)
            if temperature not in (0, 0.0, None):
                raise BadRequest("only greedy decoding is served; send temperature 0")
            prompt, images = parse_messages(job.body)
            max_tokens = int(job.body.get("max_tokens") or job.body.get("max_completion_tokens") or 512)
            out = engine.generate(prompt, images, max_tokens)
            timing = out["timing"] | {"queue_s": round(started - job.queued_at, 4)}
            n += 1
            choice = {
                "index": 0,
                "message": {"role": "assistant", "content": out["text"]},
                "finish_reason": out["finish_reason"],
            }
            if job.body.get("logprobs"):
                choice["logprobs"] = {"content": out["logprobs"]}
            job.result = {
                "id": f"bahi-{n}",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": name,
                "choices": [choice],
                "usage": {
                    "prompt_tokens": out["prompt_tokens"],
                    "completion_tokens": out["completion_tokens"],
                    "total_tokens": out["prompt_tokens"] + out["completion_tokens"],
                },
                "bahi_timing": timing,
            }
            if log:
                log.write(json.dumps({"at": time.time(), "model": name, "images": len(images)}
                                     | job.result["usage"] | timing) + "\n")
                log.flush()
        except (BadRequest, KeyError, TypeError) as exc:
            job.error = (400, f"{type(exc).__name__}: {exc}")
        except Exception as exc:  # keep serving; one bad page must not end the run
            traceback.print_exc()
            job.error = (500, f"{type(exc).__name__}: {exc}")
        finally:
            job.done.set()
            gc.collect()
            mx.clear_cache()
