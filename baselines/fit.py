"""Fit thresholds for the two baselines that use Bahi's checks, as Bahi's own are fitted.

    uv run python -m baselines.fit --model-id patram1.5-7b-mlx-4bit

Run it after ``bahi.verify.fit``. It uses the same function, the same target and the
same development bills, but each baseline's own readings: a single read never earns the
trust of several, so thresholds fitted for Bahi would send most of its fields to review.
Needs the extractions that a development run writes. Calls no model.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from bahi.eval.runner import AS_OF, MANIFEST, Paths, read_extractions, read_records
from bahi.pipeline import one_pass
from bahi.schemas import Extraction, read_manifest
from bahi.verify.fit import fit
from bahi.verify.policy import load_policy

POLICY_PATH = Path(__file__).with_name("policy.json")
DEFAULT_TARGET = 0.005      # used until Bahi's own thresholds are fitted; then theirs


def baseline_thresholds() -> dict[str, dict]:
    return json.loads(POLICY_PATH.read_text(encoding="utf-8"))


def development_readings(paths: Paths, model_id: str) -> dict[str, list[Extraction]]:
    """What each baseline read. A system is left out when its development run is not there."""
    found = {}
    patram = paths.extractions(model_id, "dev")
    if patram.exists():
        found["patram_single_pass_checked"] = [one_pass(x) for x in read_extractions(patram).values()]
    records = paths.records(model_id, "dev", "ocr_rules")
    if records.exists():
        for engine in {r.model_id for r in read_records(records).values()} - {model_id}:   # a failed bill names Patram
            found["ocr_rules_checked"] = list(read_extractions(paths.extractions(engine, "dev")).values())
    return found


def fit_baselines(readings: dict[str, list[Extraction]], manifest: Path = MANIFEST) -> dict[str, dict]:
    shared = load_policy()
    truth = {e.doc_id: e for e in read_manifest(manifest, split="dev")}
    out = baseline_thresholds()
    for system, extractions in readings.items():
        print(f"\n=== {system}")
        start = shared | {"thresholds": out[system]["thresholds"]}
        fitted = fit(extractions, truth, start, AS_OF, shared.get("target", DEFAULT_TARGET))
        out[system] = {k: fitted[k] for k in ("fitted", "target", "documents", "thresholds")}
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model-id", required=True, help="the build whose development run to use")
    readings = development_readings(Paths(), ap.parse_args(argv).model_id)
    if missing := set(baseline_thresholds()) - set(readings):
        raise SystemExit(f"no development run for {', '.join(sorted(missing))}; "
                         "run: uv run python -m bahi.eval --split dev")
    fitted = fit_baselines(readings)
    POLICY_PATH.write_text(json.dumps(fitted, indent=2) + "\n", encoding="utf-8")
    print(f"\nwrote {POLICY_PATH.name}")


if __name__ == "__main__":
    main()
