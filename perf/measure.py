"""Speed, memory and power of reading development bills on an already running server.

    uv run python -m perf.measure --endpoint http://127.0.0.1:8077/v1 --bills 20 [--idle-seconds 200]

Every call is real (the cache directory is new and empty). Run it with nothing else
using the GPU, on a freshly started server for each precision.

Power, without admin rights, comes from the battery controller (``ioreg``). It is the
whole laptop (screen, disk and all), not the GPU. The controller samples once a second
but publishes only once a minute; we divide the change in its running total by the
change in its sample count, which gives a true average over whole minutes. Minutes cut
by the start or end of a window are left out, so short windows give no figure. Charger
losses are not included. Readings on battery have the same source but have not been
checked against a run on battery.

On a server that is not this project's local one (no ``bits`` and ``load_s`` in
/health), power, load time and memory are null: pass --hardware to name the machine.
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import subprocess
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import requests

from bahi.client import REPO, PatramClient, _safe
from bahi.eval.runner import AS_OF, MANIFEST
from bahi.pipeline import load_pages, run_bill
from bahi.schemas import read_manifest

OUT = REPO / "results" / "perf"
IDLE_SECONDS = 200        # the readings update every 60 s: this holds at least two whole minutes
QUEUE_LIMIT_S = 0.5       # a longer wait means somebody else was using the server


def _run(*cmd: str) -> str | None:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def machine() -> dict:
    """Named fields only: the raw system reports also hold serial numbers and names."""
    if platform.system() != "Darwin":
        return {"chip": platform.processor() or None, "gpu_cores": None, "memory_gb": None,
                "os": f"{platform.system()} {platform.release()}"}
    memory = _run("sysctl", "-n", "hw.memsize")
    try:
        cores = int(json.loads(_run("system_profiler", "-json", "SPDisplaysDataType"))["SPDisplaysDataType"][0]["sppci_cores"])
    except (TypeError, ValueError, KeyError, IndexError):
        cores = None
    version = _run("sw_vers", "-productVersion")
    return {"chip": _run("sysctl", "-n", "machdep.cpu.brand_string"), "gpu_cores": cores,
            "memory_gb": round(int(memory) / 2**30) if memory else None,
            "os": f"macOS {version}" if version else None}


# --- Power ------------------------------------------------------------------------------


def _signed(n: int) -> int:
    return n - 2**64 if n >= 2**63 else n      # ioreg prints negative numbers as huge positive ones


def parse_power(text: str) -> dict | None:
    """One published reading out of ``ioreg -rn AppleSmartBattery -w0``."""
    block = re.search(r'"PowerTelemetryData" = \{([^}]*)\}', text)
    stamp = re.search(r'"UpdateTime" = (\d+)', text)
    if not block or not stamp:
        return None
    data = {k: _signed(int(v)) for k, v in re.findall(r'"(\w+)"=(\d+)', block.group(1))}
    try:
        reading = {"at": int(stamp.group(1)), "system_load_mw": data["SystemLoad"],
                   "accumulated_mw": data["AccumulatedSystemLoad"], "samples": data["SystemLoadAccumulatorCount"]}
    except KeyError:
        return None
    reading["system_power_in_mw"] = data.get("SystemPowerIn")
    reading["battery_power_mw"] = data.get("BatteryPower")
    for key, name in (("external_power", "ExternalConnected"), ("charging", "IsCharging")):
        found = re.search(rf'"{name}" = (Yes|No)', text)
        reading[key] = found.group(1) == "Yes" if found else None
    return reading


def read_power() -> dict | None:
    text = _run("ioreg", "-rn", "AppleSmartBattery", "-w0")
    return parse_power(text) if text else None


class Sampler:
    """Collects every published reading while the block runs."""

    def __init__(self, read, every_s: float = 5):
        self.read, self.every_s = read, every_s
        self.readings: dict[int, dict] = {}
        self._stop = threading.Event()

    def _take(self) -> None:
        reading = self.read()
        if reading:
            self.readings[reading["at"]] = reading

    def _loop(self) -> None:
        while not self._stop.wait(self.every_s):
            self._take()

    def __enter__(self):
        self.start = time.time()
        self._take()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._thread.join()
        self._take()
        self.end = time.time()


def power_summary(readings: list[dict], start: float, end: float) -> dict:
    """Average power between the first and last reading published inside the window."""
    inside = sorted((r for r in readings if start <= r["at"] <= end), key=lambda r: r["at"])
    steps = [(b["accumulated_mw"] - a["accumulated_mw"], b["samples"] - a["samples"])
             for a, b in zip(inside, inside[1:])]
    steps = [(total, n) for total, n in steps if n > 0 and total >= 0]
    samples = sum(n for _, n in steps)
    return {"mean_w": sum(t for t, _ in steps) / samples / 1000 if samples else None,
            "max_1min_w": max(t / n for t, n in steps) / 1000 if steps else None,
            "intervals": len(steps), "samples": samples,
            "on_external_power": sorted({r["external_power"] for r in inside if r["external_power"] is not None}),
            "charging": sorted({r["charging"] for r in inside if r["charging"] is not None}),
            "readings": inside}


# --- Server and calls ---------------------------------------------------------------------


def health(endpoint: str) -> dict | None:
    """/health of this project's server. Others (vLLM has an empty one) give None."""
    url = endpoint.rstrip("/").removesuffix("/v1") + "/health"
    try:
        body = requests.get(url, timeout=30).json()
    except (requests.RequestException, ValueError):
        return None
    return body if isinstance(body, dict) and "bits" in body and "load_s" in body else None


class Timed:
    """Passes calls through and keeps what each one cost."""

    def __init__(self, inner, pages: list[bytes]):
        self.inner, self.model_id, self.pages = inner, inner.model_id, pages
        self.calls: list[dict] = []

    def read(self, images, prompt, max_tokens, tag):
        r = self.inner.read(images, prompt, max_tokens, tag)
        if not all(i in self.pages for i in images):      # a cut-out of a page
            kind = "crop_later" if r.timing and r.timing["prefix_cached"] else "crop_first"
        elif r.timing:
            kind = "later_prompt" if r.timing["prefix_cached"] else "first_prompt"
        else:          # no server timings: go by order
            kind = "later_prompt" if any(not c["kind"].startswith("crop") for c in self.calls) else "first_prompt"
        self.calls.append({"pass_id": tag.pass_id, "kind": kind, "latency_s": r.latency_s,
                           "prompt_tokens": r.prompt_tokens, "completion_tokens": r.completion_tokens,
                           "finish_reason": r.finish_reason, "cached": r.cached, "timing": r.timing})
        return r


# --- Summary ------------------------------------------------------------------------------


def spread(values: list[float]) -> dict | None:
    if not values:
        return None
    return {"n": len(values), "median": float(np.median(values)), "p95": float(np.percentile(values, 95))}


def decode_rate(calls: list[dict]) -> float | None:
    """Tokens per second after the first. At the token limit the last step is never computed."""
    timed = [c for c in calls if c["timing"]]
    steps = sum(c["completion_tokens"] - (c["finish_reason"] == "length") for c in timed)
    seconds = sum(c["timing"]["decode_s"] for c in timed)
    return steps / seconds if seconds > 0 else None


def summarise(bills: list[dict], power: dict | None, idle: dict | None) -> dict:
    """Speed counts only bills that were read; a failed bill would look fast."""
    good = [b for b in bills if b["error"] is None]
    calls = [c for b in good for c in b["calls"]]
    pages = sum(b["pages"] for b in good)
    seconds = sum(b["seconds"] for b in good)
    prompts = {}
    for kind in ("first_prompt", "later_prompt", "crop_first", "crop_later"):
        of_kind = [c for c in calls if c["kind"] == kind]
        prompts[kind] = {
            "total_s": spread([c["latency_s"] for c in of_kind]),
            "before_first_token_s": spread([c["timing"]["preprocess_s"] + c["timing"]["prefill_s"]
                                            for c in of_kind if c["timing"]])}
    mean_w = power["mean_w"] if power else None
    return {
        "bills_read": len(good), "bills_failed": len(bills) - len(good), "pages": pages, "calls": len(calls),
        "bills_with_extraction_errors": sum(1 for b in good if b["extraction_errors"]),
        "seconds_per_bill": spread([b["seconds"] for b in good]),
        "seconds_per_page": spread([b["seconds"] / b["pages"] for b in good]),
        "mean_seconds_per_page": seconds / pages if pages else None,
        "pages_per_minute": 60 * pages / seconds if seconds else None,
        "prompts": prompts,
        "output_tokens_per_s": decode_rate(calls),
        "prompt_tokens_per_call": spread([c["prompt_tokens"] for c in calls]),
        "prompt_tokens_per_bill": spread([sum(c["prompt_tokens"] for c in b["calls"]) for b in good]),
        "output_tokens_per_bill": spread([sum(c["completion_tokens"] for c in b["calls"]) for b in good]),
        "mean_power_w": mean_w,
        "max_1min_power_w": power["max_1min_w"] if power else None,
        "idle_power_w": idle["mean_w"] if idle else None,
        "energy_per_page_j": mean_w * seconds / pages if mean_w and pages else None,
    }


def warnings_for(bills: list[dict], power: dict | None, idle: dict | None) -> list[str]:
    calls = [c for b in bills for c in b["calls"]]
    out = []
    if n := sum(1 for b in bills if b["error"] is not None):
        out.append(f"{n} bills failed and are left out of the speed figures.")
    if n := sum(1 for c in calls if c["cached"]):
        out.append(f"{n} calls were answered from the cache, so they were not timed afresh.")
    if n := sum(1 for c in calls if c["timing"] and c["timing"]["queue_s"] > QUEUE_LIMIT_S):
        out.append(f"{n} calls waited in the server's queue: something else was using the model.")
    for name, p in (("working", power), ("idle", idle)):
        if p is None:
            continue
        if p["intervals"] < 2:
            out.append(f"Only {p['intervals']} whole minutes of power readings while {name}; do not rely on it.")
        if False in p["on_external_power"]:
            out.append(f"The laptop was on battery for part of the {name} window (not a checked path).")
        if True in p["charging"]:
            out.append(f"The battery was charging during the {name} window; charging power is not counted.")
    return out


def measure(client, docs: list[tuple[str, list[bytes]]], info: dict | None, *, local: bool,
            power_reader=None, idle_s: float = IDLE_SECONDS, out_dir: Path = OUT, hardware: str | None = None,
            describe=machine, health_after=lambda: None, every_s: float = 5) -> Path:
    """``local``: the model runs on this machine, so its description and power are the model's."""
    power_reader = power_reader if local else None
    idle = None
    if power_reader and idle_s > 0:
        print(f"Measuring idle power for {idle_s:.0f} s. Leave the laptop alone.", flush=True)
        with Sampler(power_reader, every_s) as sampler:
            time.sleep(idle_s)
        idle = power_summary(list(sampler.readings.values()), sampler.start, sampler.end)

    bills = []
    with Sampler(power_reader or (lambda: None), every_s) as sampler:
        for i, (doc_id, pages) in enumerate(docs, 1):
            timed = Timed(client, pages)
            started = time.monotonic()
            error, problems = None, []
            try:
                _, extraction = run_bill(timed, doc_id, "dev", pages, as_of=AS_OF)
                problems = list(extraction.errors)
            except Exception as exc:        # recorded; one bad bill must not lose the run
                error = f"{type(exc).__name__}: {exc}"
            seconds = time.monotonic() - started
            bills.append({"doc_id": doc_id, "pages": len(pages), "seconds": round(seconds, 4), "error": error,
                          "extraction_errors": problems, "calls": timed.calls})
            print(f"[{i}/{len(docs)}] {doc_id}: {seconds:.1f} s, {len(timed.calls)} calls"
                  + (f", FAILED {error}" if error else ""), flush=True)
    power = power_summary(list(sampler.readings.values()), sampler.start, sampler.end) if power_reader else None

    after = health_after() or info
    result = {
        "model_id": client.model_id,
        "bits": info["bits"] if info else None,
        "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "server": "local MLX" if info else "other",
        "machine": describe() if local else None,
        "hardware": hardware,
        "load_s": info["load_s"] if info else None,
        # MLX's own peak since the server started, not the whole process.
        "peak_memory_bytes": after["memory"]["peak_bytes"] if after else None,
        "summary": summarise(bills, power, idle),
        "warnings": warnings_for(bills, power, idle),
        "power": {"source": "ioreg AppleSmartBattery PowerTelemetryData, AccumulatedSystemLoad / count",
                  "working": power, "idle": idle} if power_reader else None,
        "bills": bills,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{_safe(client.model_id)}.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return path


def dev_bills(n: int, manifest: Path = MANIFEST) -> list[tuple[str, list[bytes]]]:
    """The first n development bills. The test split is never read here."""
    entries = list(read_manifest(manifest, "dev"))[:n]
    return [(e.doc_id, [page for p in e.image_paths for page in load_pages(manifest.parent / p)])
            for e in entries]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m perf.measure", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--endpoint", default="http://127.0.0.1:8077/v1")
    p.add_argument("--model", help="the name the server expects (default: ask the server)")
    p.add_argument("--model-id", help="name of the weights and precision in our results (default: --model)")
    p.add_argument("--bills", type=int, default=20)
    p.add_argument("--idle-seconds", type=float, default=IDLE_SECONDS)
    p.add_argument("--hardware", help="describe the server's GPU, e.g. 'NVIDIA L4 24 GB, vLLM'")
    a = p.parse_args(argv)

    info = health(a.endpoint)
    local = info is not None and urlsplit(a.endpoint).hostname in ("127.0.0.1", "localhost", "::1")
    if not local and not a.hardware:
        p.error("this is not the local server: say what it runs on with --hardware")
    docs = dev_bills(a.bills)
    with tempfile.TemporaryDirectory(prefix="bahi-perf-") as cache:
        client = PatramClient(a.endpoint, a.model, a.model_id, cache_dir=cache)
        path = measure(client, docs, info, local=local, power_reader=read_power, idle_s=a.idle_seconds,
                       hardware=a.hardware, health_after=lambda: health(a.endpoint))
    result = json.loads(path.read_text(encoding="utf-8"))
    print(json.dumps(result["summary"], indent=1))
    for w in result["warnings"]:
        print(f"WARNING: {w}")
    print(f"Written to {path}")
    return 1 if result["summary"]["bills_read"] == 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
