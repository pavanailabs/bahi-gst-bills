"""Thresholds of the baselines that use our checks."""

import pytest

from bahi.eval.runner import SYSTEMS, policies
from bahi.schemas import FIELD_NAMES, Extraction, ManifestEntry, Reading, State, TruthField
from baselines.fit import baseline_thresholds, fit_baselines


def manifest_of(path, split, names):
    entries = [ManifestEntry(d, split, "classic", "clean", "clean", [], {f: TruthField(names.get(d) if f == "buyer_name" else None)
                                                                         for f in FIELD_NAMES}, []) for d in names]
    path.write_text("".join(e.to_json() + "\n" for e in entries))
    return path


def single_reads(values, corpus="dev"):
    """One reading per bill: (value, word confidence)."""
    return [Extraction(d, corpus, "tesseract", {"buyer_name": [Reading("p1", State.PRESENT, v, v, conf)]})
            for d, (v, conf) in values.items()]


def test_each_system_with_checks_has_its_own_thresholds():
    used = policies()
    assert set(used) == {s for s in SYSTEMS if s == "bahi" or s.endswith("_checked")} == {"bahi", *baseline_thresholds()}
    assert all(p["rules"] == used["bahi"]["rules"] and set(p["thresholds"]) == set(used["bahi"]["thresholds"]) for p in used.values())


def test_a_single_read_can_earn_acceptance_on_its_own_scale(tmp_path):
    """One read never reaches the trust of two, so under Bahi's threshold nothing would be accepted."""
    names = {f"d{i}": f"shop {i}" for i in range(20)}
    manifest = manifest_of(tmp_path / "manifest.jsonl", "dev", names)
    reads = single_reads({d: (v, 0.9) for d, v in names.items()} | {"d0": ("shop o", 0.4)})
    before = baseline_thresholds()
    fitted = fit_baselines({"ocr_rules_checked": reads}, manifest)
    assert fitted["ocr_rules_checked"]["fitted"] and fitted["ocr_rules_checked"]["documents"] == 20
    assert 0.5 <= fitted["ocr_rules_checked"]["thresholds"]["text"] < 0.6           # above the wrong read, below the right ones
    assert fitted["patram_single_pass_checked"] == before["patram_single_pass_checked"]
    assert baseline_thresholds() == before                                          # nothing is written


def test_fitting_refuses_anything_but_development_bills(tmp_path):
    manifest = manifest_of(tmp_path / "manifest.jsonl", "test", {"t0": "shop"})
    with pytest.raises(ValueError, match="development"):
        fit_baselines({"ocr_rules_checked": single_reads({"t0": ("shop", 0.9)}, "test")}, manifest)
