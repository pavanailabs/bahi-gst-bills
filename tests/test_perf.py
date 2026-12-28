import json
import time
from types import SimpleNamespace

import pytest

from bahi.client import Response
from perf import cost, measure

IOREG = '''  "ExternalConnected" = Yes
  "IsCharging" = No
  "PowerTelemetryData" = {"SystemLoad"=89789,"AccumulatedSystemLoad"=5000,"SystemLoadAccumulatorCount"=10,"SystemPowerIn"=89405,"BatteryPower"=18446744073709551232}
  "UpdateTime" = 1798399959
  "Serial" = "SECRET123"
'''


def reading(at, accumulated, samples, external=True, charging=False):
    return {"at": at, "accumulated_mw": accumulated, "samples": samples,
            "external_power": external, "charging": charging}


def test_parse_power_keeps_named_values_and_signs():
    r = measure.parse_power(IOREG)
    assert r["system_load_mw"] == 89789 and r["battery_power_mw"] == -384
    assert r["external_power"] is True and r["charging"] is False
    assert "SECRET123" not in json.dumps(r)
    assert measure.parse_power("nothing here") is None


def test_power_is_averaged_over_whole_intervals_inside_the_window():
    # minute 1 averages 30 W, minute 2 averages 40 W; the readings outside the window are ignored
    readings = [reading(40, 0, 0), reading(100, 1_000_000, 60), reading(160, 2_800_000, 120),
                reading(220, 5_200_000, 180), reading(280, 9_900_000, 240)]
    p = measure.power_summary(readings, start=90, end=230)
    assert p["mean_w"] == pytest.approx(35.0) and p["max_1min_w"] == pytest.approx(40.0)
    assert p["intervals"] == 2 and p["samples"] == 120


def test_one_reading_gives_no_power():
    p = measure.power_summary([reading(100, 1, 1)], 0, 200)
    assert p["mean_w"] is None and p["max_1min_w"] is None
    assert any("0 whole minutes" in w for w in measure.warnings_for([], p, None))


def test_percentiles():
    s = measure.spread([1, 2, 3, 4, 10])
    assert s["median"] == 3 and s["p95"] == pytest.approx(8.8)     # 4 + 0.8 * (10 - 4)


def call(kind="first_prompt", tokens=11, reason="stop", decode_s=1.0, queue_s=0.0):
    return {"pass_id": "p1", "kind": kind, "latency_s": 2.0, "prompt_tokens": 100, "completion_tokens": tokens,
            "finish_reason": reason, "cached": False,
            "timing": {"preprocess_s": 0.1, "prefill_s": 0.4, "decode_s": decode_s, "queue_s": queue_s}}


def test_decode_rate_drops_the_uncomputed_step_at_the_limit():
    assert measure.decode_rate([call(tokens=10), call(tokens=11, reason="length")]) == pytest.approx(10.0)


def test_summary_energy_and_failed_bills():
    bills = [{"pages": 2, "seconds": 20.0, "error": None, "extraction_errors": [], "calls": [call()]},
             {"pages": 1, "seconds": 0.1, "error": "boom", "extraction_errors": [], "calls": []}]
    s = measure.summarise(bills, {"mean_w": 50.0, "max_1min_w": 60.0}, {"mean_w": 10.0})
    assert s["bills_failed"] == 1 and s["pages"] == 2
    assert s["pages_per_minute"] == 6 and s["seconds_per_page"]["median"] == 10
    assert s["energy_per_page_j"] == 500                          # 50 W x 20 s / 2 pages
    assert s["prompts"]["first_prompt"]["before_first_token_s"]["median"] == pytest.approx(0.5)


class Stub:
    model_id = "stub"

    def __init__(self, timing):
        self.timing, self.n = timing, 0

    def read(self, images, prompt, max_tokens, tag):
        self.n += 1
        timing = None if not self.timing else {"preprocess_s": 0.1, "prefill_s": 0.2, "decode_s": 0.5,
                                              "queue_s": 0.0, "prefix_cached": self.n > 1}
        return Response("x", 1.0, 100, 5, "stop", None, timing=timing)


def fake_run_bill(client, doc_id, corpus, pages, **kw):
    assert corpus == "dev"
    time.sleep(0.01)
    for i, images in enumerate((pages, pages, [b"crop"])):
        client.read(images, "q", 10, SimpleNamespace(pass_id=f"p{i}"))
    return None, SimpleNamespace(errors=[])


@pytest.mark.parametrize("timing", [True, False])
def test_call_kinds(monkeypatch, tmp_path, timing):
    monkeypatch.setattr(measure, "run_bill", fake_run_bill)
    info = {"bits": 4, "load_s": 3.0, "memory": {"peak_bytes": 7}}
    path = measure.measure(Stub(timing), [("dev-000", [b"page"])], info, local=True, idle_s=0, out_dir=tmp_path,
                           describe=lambda: {"chip": "test"})
    result = json.loads(path.read_text())
    assert [c["kind"] for c in result["bills"][0]["calls"]] == ["first_prompt", "later_prompt", "crop_later" if timing else "crop_first"]
    assert result["peak_memory_bytes"] == 7 and result["load_s"] == 3.0


def test_other_server_has_null_power_load_and_memory(monkeypatch, tmp_path):
    monkeypatch.setattr(measure, "run_bill", fake_run_bill)

    def never():
        raise AssertionError("this machine's power says nothing about another server")

    path = measure.measure(Stub(False), [("dev-000", [b"page"])], None, local=False, power_reader=never,
                           out_dir=tmp_path, hardware="L4", describe=never)
    r = json.loads(path.read_text())
    assert r["machine"] is r["power"] is r["load_s"] is r["peak_memory_bytes"] is r["bits"] is None
    assert r["summary"]["mean_power_w"] is r["summary"]["energy_per_page_j"] is None
    assert r["summary"]["pages_per_minute"] > 0 and r["summary"]["output_tokens_per_s"] is None


def test_only_our_health_counts_as_local(monkeypatch):
    class Empty:
        def json(self):
            raise ValueError("empty body, as vLLM sends")

    monkeypatch.setattr(measure.requests, "get", lambda *a, **k: Empty())
    assert measure.health("http://127.0.0.1:8000/v1") is None


def test_only_development_bills(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(measure, "read_manifest",
                        lambda path, split: seen.append(split) or iter([]))
    assert measure.dev_bills(5, tmp_path / "m.jsonl") == [] and seen == ["dev"]


def test_cost_formula(tmp_path):
    # 36 kJ = 0.01 kWh a page -> 10 kWh per 1000 pages x 7.60
    assert cost.electricity_per_1000(36_000, 7.60) == pytest.approx(76.0)
    assert cost.electricity_per_1000(None, 7.60) is None
    # 3 x 250 x 4 x 3600 = 10,800,000 s of reading; INR 10,800,000 is 1 rupee a second
    assert cost.hardware_per_1000(10_800_000, 30) == pytest.approx(30_000)
    measured = {"model_id": "m4", "bits": 4, "server": "local MLX", "hardware": None, "warnings": [],
                "summary": {"mean_seconds_per_page": 36.0, "energy_per_page_j": None, "pages": 20}}
    (tmp_path / "m4.json").write_text(json.dumps(measured))
    assert cost.main(tmp_path) == 0 and cost.main(tmp_path) == 0      # its own cost.json is not an input
    c = json.loads((tmp_path / "cost.json").read_text())
    assert c["measured"][0]["total_inr"] is None and c["measured"][0]["electricity_inr"] is None
    gpu = c["cloud_gpus_calculation"][0]
    assert gpu["at_laptop_speed_inr"]["m4"] == pytest.approx(0.9664 * 92.8311 * 10)
    assert "n/a" in (tmp_path / "cost.md").read_text()


def test_cost_total_with_measured_energy():
    a = json.loads(cost.ASSUMPTIONS.read_text())
    a["tariff"]["value"], a["laptop"]["value"] = 7.60, 10_800_000
    m = {"model_id": "m4", "bits": 4, "server": "local MLX", "warnings": [],
         "summary": {"mean_seconds_per_page": 30.0, "energy_per_page_j": 1800.0, "pages": 20}}
    r = cost.build([m], a)["measured"][0]
    # 1800 J = 0.0005 kWh -> 0.5 kWh per 1000 pages -> INR 3.80; hardware 30 s x 1 INR/s x 1000 = 30,000
    assert r["electricity_inr"] == pytest.approx(3.8) and r["total_inr"] == pytest.approx(30_003.8)


def test_a_rented_gpu_is_priced_by_its_own_speed():
    a = json.loads(cost.ASSUMPTIONS.read_text())
    m = {"model_id": "full", "bits": None, "server": "other", "hardware": "NVIDIA L4, 24 GB", "warnings": [],
         "summary": {"mean_seconds_per_page": 36.0, "energy_per_page_j": None, "pages": 20}}
    c = cost.build([m, {**m, "hardware": "Another GPU"}], a)
    assert [r["total_inr"] for r in c["rented"]] == [pytest.approx(490.0)]      # 36 s x 1000 = 10 hours at 49
    assert not c["measured"] and len(c["not_included"]) == 1
    assert "490.00" in cost.markdown(c)
