"""Expected values here are worked out by hand; see the comments beside them."""

import io
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from bahi.client import CallTag, PatramClient, Response
from bahi.eval import __main__ as cli
from bahi.eval import freeze
from bahi.eval import metrics as M
from bahi.eval.compare import compare
from bahi.eval.runner import Paths, read_records
from bahi.eval.tables import Scored, likely_cause
from bahi.schemas import (FIELD_NAMES, BillResult, CallInfo, Extraction, FieldResult, LineItem, LinesReading,
                          ManifestEntry, Reading, Reason, State, Status, TruthField, read_manifest)
from benchmarks.base import BenchDoc, Benchmark

A, R, B = Status.ACCEPT, Status.REVIEW, Status.ABSTAIN


def cell(doc, kind, truth, value, status, trust=0.5, name="invoice_total"):
    return M.Cell(doc, name, kind, truth, value, status, trust)


# Bill 1: two present fields, one right and accepted, one wrong and accepted; one absent field, blank and accepted.
# Bill 2: one present field left blank and abstained; one absent field with an invented value, accepted;
#         one obscured field with a wrong value, accepted.
CELLS = [
    cell("b1", "present", 100, 100, A, 0.9),
    cell("b1", "present", 200, 250, A, 0.6, "cgst"),
    cell("b1", "absent", None, None, A, 0.9, "igst"),
    cell("b2", "present", 300, None, B, 0.0),
    cell("b2", "absent", None, 7, A, 0.6, "igst"),
    cell("b2", "obscured", "X1", "X7", A, 0.9, "invoice_number"),
]
BILLS = ["b1", "b2"]


def test_reading_separates_present_absent_and_obscured():
    r = M.reading(CELLS, BILLS)
    assert (r["present_accuracy"].num, r["present_accuracy"].den) == (1, 3)
    assert (r["absent_correct_blank"].num, r["absent_correct_blank"].den) == (1, 2)
    assert (r["bills_all_critical_correct"].num, r["bills_all_critical_correct"].den) == (0, 2)


def test_critical_check_ignores_obscured_but_not_invented_values():
    ok = [cell("b", "present", 1, 1, A), cell("b", "obscured", "X", "Y", R, name="invoice_number")]
    assert M.reading(ok, ["b"])["bills_all_critical_correct"].num == 1
    assert M.reading(ok + [cell("b", "absent", None, 5, A, name="igst")], ["b"])["bills_all_critical_correct"].num == 0
    assert M.reading(ok + [cell("b", "present", "x", "y", A, name="buyer_name")], ["b"])["bills_all_critical_correct"].num == 1


def test_trust_on_present_and_on_all_fields():
    p, t = M.trust(CELLS, BILLS, M.present), M.trust(CELLS, BILLS)
    counts = {k: (v.num, v.den) for k, v in p.items()}
    assert counts == {"coverage": (2, 3), "accepted_accuracy": (1, 2), "silent_error": (1, 3), "silent_wrong_value": (1, 3),
                      "silent_blank": (0, 3), "review": (0, 3), "abstain": (1, 3)}
    counts = {k: (v.num, v.den) for k, v in t.items()}   # the invented value and the guess under a stamp now count
    assert counts == {"coverage": (5, 6), "accepted_accuracy": (2, 5), "silent_error": (3, 6), "silent_wrong_value": (3, 6),
                      "silent_blank": (0, 6), "review": (0, 6), "abstain": (1, 6)}


def test_accepted_blank_on_a_printed_field_is_a_silent_error():
    t = M.trust([cell("b", "present", 5, None, A)], ["b"])
    assert t["silent_error"].num == t["silent_blank"].num == 1 and t["silent_wrong_value"].num == 0


def test_abstaining_on_everything_is_safe_and_useless():
    cells = [cell("b1", "present", 1, None, B, 0.0), cell("b2", "present", 2, None, B, 0.0)]
    t = M.trust(cells, BILLS)
    assert t["coverage"].value == 0 and t["silent_error"].value == 0 and t["abstain"].value == 1
    assert t["accepted_accuracy"].value is None and t["accepted_accuracy"].den == 0
    assert M.operating_point(cells) is None
    assert M.reading(cells, BILLS)["present_accuracy"].value == 0


def test_empty_input():
    assert M.estimate([]).value is None
    assert M.reading([], [])["present_accuracy"].value is None
    assert M.summarise_lines([])["f1"].value is None
    assert M.speed([]) == {}


def test_interval_resamples_bills_not_fields():
    # Two bills, one all right and one all wrong. A resample of two bills gives 0, 0.5 or 1,
    # each end with probability 1/4, so the 95% interval is the whole range however many fields there are.
    e = M.estimate([(50, 50), (0, 50)])
    assert (e.value, e.low, e.high, e.exact_limit) == (0.5, 0.0, 1.0, False)
    assert M.estimate([(3, 10), (7, 10), (5, 10)]) == M.estimate([(3, 10), (7, 10), (5, 10)])


def test_zero_events_do_not_claim_certainty():
    e = M.estimate([(0, 15)] * 80)
    assert (e.value, e.low, e.exact_limit) == (0.0, 0.0, True)
    assert e.high == pytest.approx(0.0451, abs=1e-4)       # exact binomial limit for 0 of 80, from standard tables
    full = M.estimate([(1, 1)] * 80)
    assert full.high == 1.0 and full.low == pytest.approx(0.9549, abs=1e-4)


def test_paired_difference():
    same = M.paired_difference([(1, 2), (2, 2)], [(1, 2), (2, 2)])
    assert (same.value, same.low, same.high, same.includes_zero) == (0, 0, 0, True)
    # Every bill is one field better in the first, so every resample gives exactly +0.1.
    better = M.paired_difference([(9, 10), (8, 10), (10, 10)], [(8, 10), (7, 10), (9, 10)])
    assert better.value == pytest.approx(0.1) and better.low == pytest.approx(0.1) and not better.includes_zero
    with pytest.raises(ValueError):
        M.paired_difference([(1, 1)], [(1, 1), (1, 1)])


def test_risk_coverage_moves_ties_together():
    # Trust 0.9: three cells, one wrong. 0.6: two more, both wrong. 0.0: the last, wrong.
    points = M.risk_coverage(CELLS)
    assert [p["threshold"] for p in points] == [0.9, 0.6, 0.0]
    assert [(round(p["coverage"] * 6), round(p["risk"] * p["coverage"] * 6)) for p in points] == [(3, 1), (5, 3), (6, 4)]
    assert M.operating_point(CELLS) == {"coverage": 5 / 6, "risk": 3 / 5}


def line(description, amount, **more):
    return M.line_values(LineItem(description=description, taxable_amount=amount, **more))


def test_lines_match_on_amount_then_description():
    truth = [line("steel bolts", 100, hsn="7318"), line("steel nuts", 100, hsn="7318"), line("copper wire", 500)]
    got = [line("steel nuts", 100, hsn="7318"), line("steel bolts", 100, hsn="7316"), line("copper wires", 900),
           line("grand total", 700)]
    assert M.match_lines(truth, got) == [(0, 1), (1, 0), (2, 2)]    # equal amounts sorted out by description
    s = M.score_lines(truth, got)
    assert (s.truth, s.got, s.matched, s.exact) == (3, 4, 3, 1)      # only "steel nuts" has every column right
    assert s.columns["taxable_amount"] == (2, 3) and s.columns["hsn"] == (1, 2) and s.columns["description"] == (2, 3)
    assert s.columns["unit"] == (0, 0)
    total = M.summarise_lines([s, M.score_lines([], []), M.score_lines([line("tea", 50)], [])])
    assert (total["precision"].num, total["precision"].den) == (3, 4)
    assert (total["recall"].num, total["recall"].den) == (3, 4)
    assert (total["f1"].num, total["f1"].den) == (6, 8) and (total["exact_f1"].num, total["exact_f1"].den) == (2, 8)


def test_lines_without_anything_in_common_do_not_match():
    assert M.match_lines([line("steel bolts", 100)], [line("zzz", 900)]) == []
    assert M.match_lines([line("steel bolts", None)], [line("zzz", None)]) == []     # two missing amounts are not equal
    assert M.match_lines([line(None, 100)], [line(None, 900)]) == []                 # nor are two missing descriptions


def entry(doc="d", case="clean", reasons=(), flagged=(), hidden=(), **truth):
    fields = {f: TruthField(truth.get(f), legible=f not in hidden) for f in FIELD_NAMES}
    return ManifestEntry(doc, "dev", "classic", "clean", case, [], fields, [], list(reasons), list(flagged))


def result(doc="d", status=A, bill=A, reasons=(), held=(), **values):
    fields = {f: FieldResult(values.get(f), R if f in held else status, [], 0.5) for f in FIELD_NAMES}
    return BillResult(doc, "dev", "bahi", "m", fields, [], A, [], bill, list(reasons))


def test_a_problem_is_caught_by_reason_or_by_holding_the_field_back():
    e = entry(case="total_mismatch", reasons=[Reason.TOTAL_MISMATCH], flagged=["invoice_total"])
    assert M.caught(e, result(reasons=[Reason.TOTAL_MISMATCH])) == (True, True)
    assert M.caught(e, result(held=["invoice_total"])) == (True, False)
    assert M.caught(e, result(reasons=[Reason.DATE_RANGE])) == (False, False)
    no_flags = entry(case="injection", reasons=[Reason.INJECTION_SUSPECTED])
    assert M.caught(no_flags, result(status=R)) == (False, False)       # nothing to hold back, so only the reason counts
    field_reason = result()
    field_reason.fields["cgst"].reasons.append(Reason.INJECTION_SUSPECTED)
    assert M.caught(no_flags, field_reason) == (True, True)
    assert M.caught(e, M.failed_result("d", "dev", "bahi", "m", FIELD_NAMES, "crash")) == (False, False)


def test_false_alarms_count_only_bills_with_nothing_wrong():
    entries = [entry("a"), entry("b"), entry("c", hidden=["invoice_number"], flagged=["invoice_number"]),
               entry("d", "total_mismatch", [Reason.TOTAL_MISMATCH])]
    results = {"a": result("a"), "b": result("b", bill=R, reasons=[Reason.TAX_SPLIT, Reason.PASSES_DISAGREE]),
               "c": result("c", bill=R), "d": result("d")}
    p = M.problem_cases(entries, results)
    assert (p["clean_with_problem_reason"].num, p["clean_with_problem_reason"].den) == (1, 2)
    assert (p["clean_sent_to_person"].num, p["clean_sent_to_person"].den) == (1, 2)
    assert p["clean_problem_reasons"] == {"tax_split": 1}
    assert p["by_case"] == {"total_mismatch": {"n": 1, "caught": 0, "named": 0}}


def test_score_bill_and_whole_bills():
    entries = [entry("a", invoice_total=100, invoice_number="X1", hidden=["invoice_number"]), entry("b", invoice_total=100)]
    results = [result("a", invoice_total=100, invoice_number="X2"), result("b", bill=R, invoice_total=90)]
    cells = [c for e, r in zip(entries, results) for c in M.score_bill(e, r)]
    kinds = {c.field: c.kind for c in cells if c.doc_id == "a"}
    assert (kinds["invoice_total"], kinds["invoice_number"], kinds["igst"]) == ("present", "obscured", "absent")
    perfect = M.LineScore(0, 0, 0, 0)
    whole = M.bill_level(cells, {"a": perfect, "b": perfect}, results)
    assert (whole["no_person_needed"].num, whole["no_person_needed"].den) == (1, 2)
    # Bill "a" was passed without a person although the value under the stamp is wrong.
    assert (whole["untouched_with_field_error"].num, whole["untouched_with_field_error"].den) == (1, 1)
    # An accepted bill with one minor field still in review needs a person.
    assert M.needs_no_person(result()) and not M.needs_no_person(result(held=["buyer_name"]))
    assert M.obscured_fields(cells) == {"n": 1, "held_back": 0, "accepted_right": 0, "accepted_wrong": 1}


def test_benchmark_scores_raw_text_and_skips_unlabelled():
    r = result(invoice_total=999)
    r.fields["invoice_total"].raw = "RM 12.50"
    norm = {"invoice_total": lambda s: re.sub(r"[^\d.]", "", s), "supplier_name": str.casefold}
    cells = M.score_benchmark("d", {"invoice_total": "12.50", "supplier_name": None}, norm, r)
    assert [(c.field, c.correct) for c in cells] == [("invoice_total", True)]
    r.fields["invoice_total"].raw = None
    with pytest.raises(ValueError):
        M.score_benchmark("d", {"invoice_total": "12.50"}, norm, r)


def test_speed_groups_calls_by_pass():
    def x(*calls):
        return Extraction("d", "dev", "m", {}, calls=[CallInfo(p, s, 0, 0, "stop", True) for p, s in calls])
    s = M.speed([x(("p1", 4.0), ("p2.top", 1.0), ("p2.totals", 2.0)), x(("p1", 6.0), ("p2.top", 3.0))])
    assert s["bill"] == {"bills": 2, "median_s": 8.0, "p95_s": pytest.approx(8.9)}
    assert s["p2"]["median_s"] == 3.0 and s["p1"]["bills"] == 2


def test_failure_causes():
    def rd(pass_id, value=None, state=State.PRESENT):
        return Reading(pass_id, state, str(value), value)
    wrong = cell("d", "present", 5, 6, A)
    assert likely_cause(wrong, [rd("p1", 6), rd("p2.a", 6)]) == "All passes agree on a wrong value"
    assert likely_cause(wrong, [rd("p1", 6), rd("p2.a", 5)]).startswith("One pass was right")
    assert likely_cause(wrong, [rd("p1", 6), rd("p2.a", 7)]) == "Passes disagree and none is right"
    assert likely_cause(wrong, [rd("p1", 6)]).startswith("Only one pass")
    assert likely_cause(wrong, [rd("p1", state=State.ABSENT)]) == "The model said the field is not on the page"
    assert likely_cause(wrong, [rd("p1", state=State.UNREADABLE)]) == "The model said it could not read the field"
    assert likely_cause(wrong, [rd("p1")]).startswith("Text was read")
    assert likely_cause(wrong, []) == "The bill could not be processed"
    assert likely_cause(cell("d", "absent", None, 6, A), [rd("p1", 6)]) == "Nothing is printed, but a value was read"


def test_compare_counts_differences_and_keeps_shared_bills():
    def scored(values):
        results = {d: result(d, invoice_total=v) for d, v in values.items()}
        cells = [c for d in values for c in M.score_bill(entry(d, invoice_total=100), results[d])]
        return Scored(list(values), {"bahi": cells}, {}, {"bahi": results})
    x = compare(scored({"a": 100, "b": 100, "c": 1}), scored({"a": 100, "b": 7}))
    assert (x["bills"], x["unpaired"], x["values_differ"], x["values"]) == (2, ["c"], 1, 30)
    d = x["difference"]["reading_accuracy"]
    assert d.value == 0.5 and d.low == 0 and d.includes_zero


# --- The command, end to end, with a stub model ---------------------------------------------

FIXTURES = Path(__file__).parent / "fixtures" / "manifest.jsonl"
def _tiny_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), "white").save(buf, "PNG")
    return buf.getvalue()


PNG = _tiny_png()
                    "1f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082")


def stub_call(self, images, prompt, max_tokens):
    if "fx-002" in prompt and "crash" in prompt:
        raise RuntimeError("boom")
    return Response(json.dumps({"invoice_total": "1,180.00"}), 2.0, 10, 5, "stop", None)


def stub_extract(prompt):
    def extract_bill(client, doc_id, corpus, images, *, fields, lines):
        readings, calls = {f: [] for f in fields}, []
        for p in ("p1", "p2.top"):
            answer = client.read(images, f"{prompt} {doc_id}", 50, CallTag(corpus, doc_id, p))
            raw = json.loads(answer.text)["invoice_total"]
            calls.append(CallInfo(p, answer.latency_s, 10, 5, "stop", answer.cached))
            for f in fields:
                hit = f == "invoice_total"
                readings[f].append(Reading(p, State.PRESENT if hit else State.ABSENT, raw if hit else None, 118000 if hit else None))
        items = [LineItem("steel bolts", "7318", "10", "pcs", "100", 100000, "18")]
        return Extraction(doc_id, corpus, client.model_id, readings, [LinesReading("p1", items)] if lines else [], calls=calls)
    return extract_bill


def stub_decide(x, policy=None, as_of=None):
    fields = {f: FieldResult(r[0].value, A, [], 0.9, r[0].raw) for f, r in x.readings.items()}
    return BillResult(x.doc_id, x.corpus, "bahi", x.model_id, fields, x.lines[0].items if x.lines else [],
                      A, [], A, [], sum(c.latency_s for c in x.calls))


def stub_ocr(images, doc_id, corpus, fields=FIELD_NAMES, lines=True, replay=False, root=None):
    readings = {f: [Reading("ocr", State.PRESENT, "1,180.00", 118000) if f == "invoice_total" else Reading("ocr", State.ABSENT)]
                for f in fields}
    return Extraction(doc_id, corpus, "tesseract-0", readings, [LinesReading("ocr", [])] if lines else [],
                      calls=[CallInfo("ocr", 0.5, 0, 0, "stop", replay)])


@pytest.fixture
def bench_and_stubs(tmp_path, monkeypatch):
    manifest = tmp_path / "target" / "manifest.jsonl"
    manifest.parent.mkdir()
    manifest.write_text(FIXTURES.read_text())
    for e in read_manifest(manifest):
        for p in e.image_paths:
            (manifest.parent / p).write_bytes(PNG)
    monkeypatch.setattr(PatramClient, "_call", stub_call)
    monkeypatch.setattr("bahi.extract.extract_bill", stub_extract("read"), raising=False)
    monkeypatch.setattr("bahi.verify.decide", stub_decide, raising=False)
    monkeypatch.setitem(sys.modules, "baselines.ocr_rules", SimpleNamespace(extract_ocr=stub_ocr))
    monkeypatch.setattr(cli, "SCRATCH", tmp_path / "scratch")
    monkeypatch.setattr(freeze, "status", lambda: {"state": "matches", "commit": "abc", "changed": []})
    docs = [BenchDoc(f"r{i}", [PNG], {"invoice_total": label}) for i, label in enumerate(["1180.00", "7.00", None])]
    mini = Benchmark("mini", "CC0", "https://example.org", ("invoice_total",), False,
                     {"invoice_total": lambda s: s.replace(",", "")}, lambda n, seed: docs[:n])
    return SimpleNamespace(root=tmp_path, args={"manifest": manifest, "published": Paths(tmp_path / "results"),
                                                "benchmarks": {"mini": mini}})


def client(tmp_path):
    return PatramClient(model="m", model_id=cli.DEFAULT_MODEL_ID, cache_dir=tmp_path / "cache")


def test_run_then_replay_gives_the_same_tables(bench_and_stubs, capsys):
    root, args = bench_and_stubs.root, bench_and_stubs.args
    live = ["--split", "dev", "--only", "target,mini"]
    assert cli.main(live, client=client(root), **args) == 0
    folder = root / "results" / "tables" / f"{cli.DEFAULT_MODEL_ID}-dev"
    first = {p.name: p.read_bytes() for p in folder.iterdir()}
    summary = json.loads(first["summary.json"])
    # fx-001 prints 1,180.00 and fx-002 prints 1,810.00, and the stub always answers 1,180.00. Each bill has
    # 13 present fields, so 1 of 26 is right; every other present field is an accepted blank.
    bahi = summary["target"]["systems"]["bahi"]
    assert (bahi["reading"]["present_accuracy"]["num"], bahi["reading"]["present_accuracy"]["den"]) == (1, 26)
    assert (bahi["trust"]["all"]["silent_wrong_value"]["num"], bahi["trust"]["all"]["silent_blank"]["num"]) == (1, 24)
    assert bahi["lines"]["exact_f1"]["value"] == 1.0
    assert summary["target"]["speed"]["patram"]["bill"]["median_s"] == 4.0
    mini = summary["benchmarks"]["mini"]["systems"]["patram_single_pass"]["reading"]["present_accuracy"]
    assert (mini["num"], mini["den"]) == (1, 2)          # the third receipt has no label
    assert summary["target"]["systems"]["ocr_rules"]["reading"]["present_accuracy"]["num"] == 1
    assert "failures.md" in first and "risk_coverage.png" in first

    def no_model(*_):
        raise AssertionError("a replay must not call the model")
    PatramClient._call = no_model
    assert cli.main(["--replay", *live], **args) == 0
    assert "0 differ from the committed ones" in capsys.readouterr().out
    again = {p.name: p.read_bytes() for p in folder.iterdir()}
    assert {k: v for k, v in again.items() if k != "risk_coverage.png"} == {k: v for k, v in first.items() if k != "risk_coverage.png"}


def test_a_changed_prompt_stops_the_replay_and_writes_nothing(bench_and_stubs, monkeypatch, capsys):
    root, args = bench_and_stubs.root, bench_and_stubs.args
    assert cli.main(["--split", "dev"], client=client(root), **args) == 0
    records = Paths(root / "results").records(cli.DEFAULT_MODEL_ID, "dev", "bahi")
    before = records.read_bytes()
    monkeypatch.setattr("bahi.extract.extract_bill", stub_extract("new prompt"), raising=False)
    assert cli.main(["--replay", "--split", "dev"], **args) == 1
    assert "cannot replay" in capsys.readouterr().err and records.read_bytes() == before


def test_a_failing_document_is_counted_and_replays_as_failed(bench_and_stubs, monkeypatch, capsys):
    root, args = bench_and_stubs.root, bench_and_stubs.args
    monkeypatch.setattr("bahi.extract.extract_bill", stub_extract("crash"), raising=False)
    assert cli.main(["--split", "dev"], client=client(root), **args) == 0
    assert "FAILED bahi on fx-002" in capsys.readouterr().out
    records = read_records(Paths(root / "results").records(cli.DEFAULT_MODEL_ID, "dev", "bahi"))
    assert M.has_failed(records["fx-002"]) and not M.has_failed(records["fx-001"])
    summary = json.loads((root / "results/tables" / f"{cli.DEFAULT_MODEL_ID}-dev" / "summary.json").read_text())
    assert summary["target"]["bills"] == 2 and summary["target"]["systems"]["bahi"]["failed_documents"] == 1
    assert cli.main(["--replay", "--split", "dev"], **args) == 0


def test_a_live_benchmark_run_needs_its_images(bench_and_stubs, capsys):
    root, args = bench_and_stubs.root, bench_and_stubs.args
    for d in args["benchmarks"]["mini"].load(3, 0):
        d.images = []
    assert cli.main(["--only", "mini"], client=client(root), **args) == 1
    assert "download" in capsys.readouterr().err


def test_unusable_labels_and_failures_are_shown(bench_and_stubs, monkeypatch, capsys):
    root, args = bench_and_stubs.root, bench_and_stubs.args
    args["benchmarks"]["mini"].load(3, 0)[2].truth["invoice_total"] = "smudge"
    args["benchmarks"]["mini"].normalise["invoice_total"] = lambda s: s.replace(",", "") if s[0].isdigit() else None
    monkeypatch.setattr("bahi.extract.extract_bill", stub_extract("crash"), raising=False)
    assert cli.main(["--split", "dev", "--only", "target,mini"], client=client(root), **args) == 0
    out = capsys.readouterr().out
    assert "1 labels that the benchmark's own normaliser cannot read" in out
    assert "scored as misses: Bahi 1, Patram, one pass 1." in out


def test_a_limited_run_leaves_published_files_alone(bench_and_stubs):
    root, args = bench_and_stubs.root, bench_and_stubs.args
    assert cli.main(["--split", "dev", "--limit", "1"], client=client(root), **args) == 0
    assert not (root / "results").exists() and (root / "scratch" / "raw").exists()


def test_test_data_is_refused_without_a_matching_freeze(bench_and_stubs, monkeypatch):
    root, args = bench_and_stubs.root, bench_and_stubs.args
    for state in ("missing", "changed"):
        monkeypatch.setattr(freeze, "status", lambda s=state: {"state": s, "commit": None, "changed": ["x"]})
        for argv in (["--split", "test"], ["--split", "dev", "--only", "mini"]):
            with pytest.raises(SystemExit, match="Refusing to read test data"):
                cli.main(argv, client=client(root), **args)
    assert cli.main(["--split", "dev"], client=client(root), **args) == 0


def test_freeze_notices_any_change(tmp_path, monkeypatch):
    monkeypatch.setattr(freeze, "_git", lambda root, *a: "" if a[0] == "status" else "c0ffee")
    for name in ("bahi/extract/prompts.py", "bahi/verify/policy.json", "bahi/normalise.py", "data/target/a.png",
                 "bahi/extract/__pycache__/x.pyc", "benchmarks/data/label.json"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("1")
    e = entry("a")
    e.image_paths = ["a.png"]
    (tmp_path / "data/target/manifest.jsonl").write_text(e.to_json() + "\n")
    assert freeze.status(tmp_path)["state"] == "missing"
    files = freeze.freeze(tmp_path)["files"]
    assert set(files) == {"bahi/extract/prompts.py", "bahi/verify/policy.json", "bahi/normalise.py", "data/target/a.png",
                          "data/target/manifest.jsonl"}
    assert freeze.status(tmp_path)["state"] == "matches"
    (tmp_path / "bahi/verify/policy.json").write_text("2")
    (tmp_path / "bahi/extract/new.py").write_text("3")
    assert freeze.status(tmp_path) == {"state": "changed", "commit": "c0ffee",
                                       "changed": ["bahi/extract/new.py", "bahi/verify/policy.json"]}
    with pytest.raises(SystemExit):
        freeze.freeze(tmp_path)
    assert freeze.freeze(tmp_path, "threshold bug")["history"][0]["reason"] == "first freeze"
