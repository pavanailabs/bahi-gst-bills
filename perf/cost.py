"""Cost per 1,000 pages, from the files perf.measure wrote and perf/assumptions.json.

    uv run python -m perf.cost

Writes results/perf/cost.md and cost.json. Only the seconds and power are measured;
prices are list prices and everything derived from them is a calculation.

    electricity = energy per page (J) / 3,600,000 x 1000 pages x tariff per kWh
    hardware    = price / (years x days x hours x 3600) x seconds per page x 1000 pages
"""

from __future__ import annotations

import json
from pathlib import Path

from bahi.client import REPO

ASSUMPTIONS = REPO / "perf" / "assumptions.json"
PERF = REPO / "results" / "perf"
YEARS, DAYS, HOURS = 3, 250, 4       # years the laptop is spread over, working days a year, hours of reading a day


def electricity_per_1000(energy_per_page_j: float | None, inr_per_kwh: float) -> float | None:
    if energy_per_page_j is None:
        return None
    return energy_per_page_j / 3_600_000 * 1000 * inr_per_kwh


def hardware_per_1000(price_inr: float, seconds_per_page: float) -> float:
    """Charges each page its share of the hours the laptop spends reading. An idle hour in
    the duty cycle would make pages dearer: this assumes the hours are filled."""
    return price_inr / (YEARS * DAYS * HOURS * 3600) * seconds_per_page * 1000


def build(measured: list[dict], a: dict) -> dict:
    tariff, price, rate = a["tariff"]["value"], a["laptop"]["value"], a["usd_inr"]["value"]
    local, rented, skipped = [], [], []
    hire = {g["hardware"]: g for g in a.get("rented_gpus", [])}
    for m in measured:
        s = m["summary"]
        seconds = s["mean_seconds_per_page"]
        if seconds is None:
            skipped.append(f"{m['model_id']}: no bill was read")
            continue
        if m["server"] != "local MLX" and m["hardware"] in hire:
            gpu = hire[m["hardware"]]
            rented.append({"model_id": m["model_id"], "name": gpu["name"], "pages": s["pages"], "seconds_per_page": seconds,
                           "inr_per_hour": gpu["value"], "total_inr": gpu["value"] * seconds * 1000 / 3600,
                           "warnings": m["warnings"]})
            continue
        if m["server"] != "local MLX":
            skipped.append(f"{m['model_id']}: measured on other hardware ({m['hardware']}), so laptop costs do not apply")
            continue
        electricity = electricity_per_1000(s["energy_per_page_j"], tariff)
        hardware = hardware_per_1000(price, seconds)
        local.append({"model_id": m["model_id"], "bits": m["bits"], "pages": s["pages"],
                      "seconds_per_page": seconds, "energy_per_page_j": s["energy_per_page_j"],
                      "electricity_inr": electricity, "hardware_inr": hardware,
                      "total_inr": None if electricity is None else electricity + hardware,
                      "warnings": m["warnings"]})
    cloud = [{"name": g["name"], "usd_per_hour": g["value"],
              "at_laptop_speed_inr": {r["model_id"]: g["value"] * rate * r["seconds_per_page"] * 1000 / 3600
                                      for r in local}} for g in a["cloud_gpus"]]
    apis = [{"name": x["name"], "usd": x["value"], "inr": x["value"] * rate} for x in a["apis"]]
    return {"duty_cycle": {"years": YEARS, "days_per_year": DAYS, "hours_per_day": HOURS},
            "measured": local, "rented": rented, "not_included": skipped, "cloud_gpus_calculation": cloud,
            "apis_list_price": apis, "assumptions": a}


def _n(value: float | None, digits: int = 2) -> str:
    return "n/a" if value is None else f"{value:,.{digits}f}"


def markdown(c: dict) -> str:
    a = c["assumptions"]
    out = ["# Cost per 1,000 pages (INR)", "",
           f"Laptop INR {a['laptop']['value']:,} over {YEARS} years x {DAYS} days x {HOURS} h/day of reading. "
           f"Electricity INR {a['tariff']['value']:.2f}/kWh (energy charge only).",
           "`electricity = J per page / 3,600,000 x 1000 x tariff`; "
           f"`hardware = price / ({YEARS} x {DAYS} x {HOURS} x 3600) x seconds per page x 1000`", "",
           "## This laptop (measured speed and power, list prices)", "",
           "| Model | Bits | Pages | s/page | J/page | Electricity only | With laptop |",
           "|---|---|---|---|---|---|---|"]
    for r in c["measured"]:
        out.append(f"| {r['model_id']} | {r['bits']} | {r['pages']} | {_n(r['seconds_per_page'])} | "
                   f"{_n(r['energy_per_page_j'], 0)} | {_n(r['electricity_inr'])} | {_n(r['total_inr'])} |")
    out += [""] + [f"- {r['model_id']}: {w}" for r in c["measured"] for w in r["warnings"]]
    out += [f"- Left out: {s}" for s in c["not_included"]]
    if c["rented"]:
        out += ["", "## A rented GPU (measured speed, the price we were charged per hour, before tax)", "",
                "One bill at a time, on a machine that is busy the whole hour. Several at once would cost less; not measured.", "",
                "| Model | GPU | Pages | s/page | INR/hour | INR per 1,000 pages |", "|---|---|---|---|---|---|"]
        out += [f"| {r['model_id']} | {r['name']} | {r['pages']} | {_n(r['seconds_per_page'])} | {r['inr_per_hour']} | "
                f"{_n(r['total_inr'])} |" for r in c["rented"]] + [""]
    out += ["", "Power is the whole laptop, without charger losses.",
            "Tax basis differs between rows: the laptop price includes all taxes; the tariff excludes duty, fuel "
            "surcharge and fixed charges; cloud and API list prices are before local taxes.",
            "", "## For context only: calculations from list prices, not measurements", "",
            "Cloud GPU large enough for the full weights. **Its speed was not measured**; the figures assume "
            "it reads as fast as this laptop did, and a fully busy machine.", "",
            "| GPU | USD/hour | At the laptop's measured speed, INR per 1,000 pages |", "|---|---|---|"]
    for g in c["cloud_gpus_calculation"]:
        at = "; ".join(f"{m}: {_n(v)}" for m, v in g["at_laptop_speed_inr"].items()) or "n/a"
        out.append(f"| {g['name']} | {g['usd_per_hour']} | {at} |")
    out += ["", "Commercial invoice extraction APIs (list price; accuracy not compared):", "",
            "| Service | USD per 1,000 pages | INR per 1,000 pages |", "|---|---|---|"]
    out += [f"| {x['name']} | {_n(x['usd'])} | {_n(x['inr'])} |" for x in c["apis_list_price"]]
    out += ["", f"16 GB Mac, list price INR {a['mac_16gb']['value']:,}. {a['mac_16gb']['what']}",
            "", "## Sources", ""]
    single = [a[k] for k in ("tariff", "laptop", "mac_16gb", "usd_inr")]
    for x in single + a.get("rented_gpus", []) + a["cloud_gpus"] + a["apis"]:
        out.append(f"- {x.get('name') or x.get('what')} ({x['source_type']}, read {x['date_read']}): {x['source_url']}")
    return "\n".join(out) + "\n"


def main(perf: Path = PERF, assumptions: Path = ASSUMPTIONS) -> int:
    files = sorted(p for p in perf.glob("*.json") if p.name != "cost.json")
    if not files:
        raise SystemExit(f"No measurements in {perf}. Run first: uv run python -m perf.measure")
    measured = [json.loads(p.read_text(encoding="utf-8")) for p in files]
    cost = build(measured, json.loads(assumptions.read_text(encoding="utf-8")))
    (perf / "cost.json").write_text(json.dumps(cost, indent=1) + "\n", encoding="utf-8")
    text = markdown(cost)
    (perf / "cost.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
