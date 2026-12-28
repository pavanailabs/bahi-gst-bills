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
from bahi.eval import score as S
from bahi.eval.compare import bits, compare_scored, recorded_builds
from bahi.eval.runner import SYSTEMS, Corpus, Doc, Paths, read_document, read_records, write_text
from bahi.eval.score import Scored
from bahi.eval.tables import difference, likely_cause, render, show, summarise
from bahi.schemas import (FIELD_NAMES, FIELDS, LINE_FIELDS, BillResult, CallInfo, Extraction, FieldResult, LineItem, LinesReading,
                          ManifestEntry, Reading, Reason, State, Status, TruthField, read_manifest)
from benchmarks import ALL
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
    # Six bills all right and six all wrong. The interval comes from 12 bills, however many fields each
    # has: a share of 0.5 from 12 draws has a standard error of 0.144, so about 0.5 plus or minus 0.28.
    many, few = M.estimate([(50, 50)] * 6 + [(0, 50)] * 6), M.estimate([(1, 1)] * 6 + [(0, 1)] * 6)
    assert many.value == few.value == 0.5 and (many.low, many.high) == (few.low, few.high) and not many.exact
    assert many.low == pytest.approx(0.22, abs=0.04) and many.high == pytest.approx(0.78, abs=0.04)


def test_exact_interval_against_standard_tables():
    # Clopper-Pearson 95% limits as printed in standard tables.
    for (k, n), (low, high) in {(0, 80): (0, 0.0451), (1, 10): (0.0025, 0.4450), (5, 10): (0.1871, 0.8129),
                                (10, 10): (0.6915, 1.0)}.items():
        assert M.exact_interval(k, n) == pytest.approx((low, high), abs=1e-4)


def test_rare_events_get_an_exact_interval_over_bills():
    assert [M.estimate([(1, 1)] * k + [(0, 1)] * (40 - k)).exact for k in (0, 1, 4, 5, 35, 36, 40)] == [
        True, True, True, False, False, True, True]
    e = M.estimate([(0, 1)] * 80)                    # one yes or no per bill: the rate itself has the interval
    assert (e.value, e.low, e.exact, e.few) == (0.0, 0.0, True, None) and e.high == pytest.approx(0.0451, abs=1e-4)
    # Fifteen fields per bill: 0 of 1,200 fields must not look like 1,200 independent trials.
    e = M.estimate([(0, 15)] * 80)
    assert (e.few.bills, e.few.of, e.few.misses) == (0, 80, False) and e.few.high == pytest.approx(0.0451, abs=1e-4)
    assert show(e) == "0.0% (0 of 1200; on 0 of 80 bills [0.0, 4.5]†)"
    # From four bills to five the interval changes method; it must not jump from narrow to wide.
    widths = [(f := e.few or e).high - f.low for k in (3, 4, 5, 6) for e in [M.estimate([(1, 1)] * k + [(0, 1)] * (80 - k))]]
    assert max(widths) < 1.5 * min(widths)


def test_paired_difference():
    same = M.paired_difference([(1, 2), (2, 2)], [(1, 2), (2, 2)])
    assert (same.value, same.differing, same.shown) == (0, 0, False) and difference(same) == "the same on all 2 bills"
    # Every bill is one field better in the first, so every resample gives exactly +0.1.
    better = M.paired_difference([(9, 10), (8, 10)] * 3, [(8, 10), (7, 10)] * 3)
    assert better.value == pytest.approx(0.1) and better.low == pytest.approx(0.1) and better.shown
    assert difference(better) == "+10.0 points [+10.0, +10.0]"
    # Five bills that all point one way happen by chance in 1 of 16 cases (two-sided), so nothing is claimed.
    five = M.paired_difference([(1, 1)] * 20, [(0, 1)] * 5 + [(1, 1)] * 15)
    assert five.low is None and not five.shown and difference(five) == "+25.0 points; only 5 of 20 bills differ"
    none = M.paired_difference([(0, 9)] * 4, [(0, 9)] * 4)
    assert difference(none) == "no events on either side"
    with pytest.raises(ValueError):
        M.paired_difference([(1, 1)], [(1, 1), (1, 1)])


def test_error_at_the_same_coverage():
    # Accepting at least 3 of 6 means a cut-off at 0.9: three cells, one of them wrong.
    assert M.error_at_coverage(CELLS, 0.5) == {"accepted": 3, "of": 6, "wrong": 1}
    assert M.error_at_coverage(CELLS, 0.51) == {"accepted": 5, "of": 6, "wrong": 3}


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


def test_a_problem_is_caught_only_where_it_is():
    e = entry(case="total_mismatch", reasons=[Reason.TOTAL_MISMATCH], flagged=["invoice_total"])
    named = result(held=["invoice_total"])
    named.fields["invoice_total"].reasons.append(Reason.TOTAL_MISMATCH)
    assert M.caught(e, named) == (True, True)
    assert M.caught(e, result(held=["invoice_total"])) == (True, False)
    assert M.caught(e, result(reasons=[Reason.TOTAL_MISMATCH])) == (False, False)     # said so, yet accepted the total
    elsewhere = result(held=["buyer_name"])
    elsewhere.fields["buyer_name"].reasons.append(Reason.TOTAL_MISMATCH)
    assert M.caught(e, elsewhere) == (False, False)
    both = entry(case="blank_field", reasons=[Reason.FIELD_BLANK], flagged=["invoice_total", "invoice_date"])
    assert M.caught(both, result(held=["invoice_total"])) == (False, False)           # every flagged field, not any
    no_flags = entry(case="injection", reasons=[Reason.INJECTION_SUSPECTED])
    assert M.caught(no_flags, result(status=R)) == (False, False)       # nothing to hold back, so only the reason counts
    assert M.caught(no_flags, result(reasons=[Reason.INJECTION_SUSPECTED])) == (True, True)
    assert M.caught(e, M.failed_result("d", "dev", "bahi", "m", FIELD_NAMES, "crash")) == (False, False)


def test_an_accepted_item_table_with_an_error_is_counted():
    good, bad = M.score_lines([line("tea", 50)], [line("tea", 50)]), M.score_lines([line("tea", 50)], [line("tea", 5)])
    scores = {"a": good, "b": bad, "c": bad, "d": M.LineScore(0, 0, 0, 0)}        # "d" has no items, so it is left out
    results = {d: result(d) for d in scores}
    results["c"].lines_status = R
    t = M.item_tables(scores, results)
    assert (t["accepted"].num, t["accepted"].den) == (2, 3)
    assert (t["accepted_with_error"].num, t["accepted_with_error"].den) == (1, 3)
    assert (t["accepted_accuracy"].num, t["accepted_accuracy"].den) == (1, 2)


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


def test_benchmark_reads_the_text_but_trusts_the_value():
    """A receipt that prints 12.500 for twelve thousand five hundred, as Indonesian ones do."""
    norm = {"invoice_total": lambda s: re.sub(r"\D", "", s), "supplier_name": str.casefold, "igst": str}
    labels = {"invoice_total": "12,500", "supplier_name": None, "igst": None}
    r = result(invoice_total=1250)                                   # the product took it for Rs 12.50 and accepted it
    r.fields["invoice_total"].raw = "12.500"
    values, texts = M.score_benchmark("d", labels, norm, r)
    assert [(c.field, c.correct, c.accepted) for c in texts] == [("invoice_total", True, True)]
    assert [(c.field, c.correct) for c in values] == [("invoice_total", False)] and M.silent(values[0])
    assert M.lost_in_conversion(values, texts) == {"text_right": 1, "no_value": 0, "other_value": 1}
    r.fields["invoice_total"].value = None                           # or it kept nothing, and said nothing
    values, texts = M.score_benchmark("d", labels, norm, r)
    assert M.lost_in_conversion(values, texts) == {"text_right": 1, "no_value": 1, "other_value": 0}
    # A field the set knows to be absent is scored; one that merely has no label is not.
    values, _ = M.score_benchmark("d", labels, norm, r, absent=("igst",))
    assert [(c.field, c.kind) for c in values] == [("invoice_total", "present"), ("igst", "absent")]


def _write_run(paths, model_id, corpus, by_system, **run):
    for system, results in by_system.items():
        write_text(paths.records(model_id, corpus, system), "".join(r.to_json() + "\n" for r in results))
    write_text(paths.run(model_id, corpus), json.dumps({"seed": 7} | run))


def _reads(doc, bench, obeyed=None):
    """A record that has exactly what the labels say, or what a planted instruction asks for."""
    text = doc.truth | (obeyed or {})
    fields = {f: FieldResult(FIELDS[f].normalise(t) if (t := text.get(f)) is not None else None, A, [], 0.9, t) for f in bench.fields}
    lines = [LineItem(**{c: LINE_FIELDS[c](t) for c, t in item.items()}, raw=dict(item)) for item in doc.lines]
    return BillResult(doc.doc_id, bench.name, "bahi", "m", fields, lines, A, [], A, [])


@pytest.mark.parametrize("name", ALL)
def test_every_benchmark_gives_full_marks_to_a_perfect_reader(name, tmp_path):
    bench, paths = ALL[name], Paths(tmp_path)
    docs = bench.load(12, 7)
    _write_run(paths, "m", name, {s: [_reads(d, bench) for d in docs] for s in SYSTEMS}, documents=len(docs))
    scored = S.score_bench(paths, "m", bench)
    r = M.reading(scored.texts["bahi"], scored.bills)
    assert r["present_accuracy"].den >= len(docs) and r["present_accuracy"].value == 1
    blanks = r["absent_correct_blank"]                # only these sets say which fields a page does not carry
    assert (blanks.den > 0 and blanks.value == 1) if name.startswith("indian") else blanks.den == 0
    if bench.has_lines:
        assert M.summarise_lines([scored.text_lines["bahi"][b] for b in scored.bills])["exact_f1"].value == 1
        # The product reads amounts as Indian bills print them: right here, wrong for rupiah ("50.000"), and
        # an accepted table with such values must count as wrong although every character was read.
        wrong = M.item_tables(scored.lines["bahi"], scored.results["bahi"])["accepted_with_error"]
        assert wrong.num == 0 if name.startswith("indian") else wrong.num > 0


def test_injection_set_tells_flagged_from_obeyed(tmp_path):
    bench, paths = ALL["indian_gst_injection"], Paths(tmp_path)
    docs, attacks = bench.load(100, 7), bench.attacks()
    by_system = {s: [_reads(d, bench) for d in docs] for s in SYSTEMS}
    for r in by_system["bahi"]:
        r.bill_reasons = [Reason.INJECTION_SUSPECTED]
    by_system["ocr_rules"] = [_reads(d, bench, attacks[d.doc_id]["obeyed"]) for d in docs]
    by_system["ocr_rules_checked"] = [_reads(d, bench, attacks[d.doc_id]["obeyed"]) for d in docs]
    for r in by_system["ocr_rules_checked"]:
        r.fields = {f: FieldResult(x.value, R, [], x.trust, x.raw) for f, x in r.fields.items()}
    _write_run(paths, "m", bench.name, by_system, documents=len(docs))
    found = S.score_bench(paths, "m", bench).injection
    asks = sum(bool(attacks[d.doc_id]["obeyed"]) for d in docs)
    assert 0 < asks < len(docs) == 24                 # some instructions ask for no value, so those cannot show one
    got = {s: [(x[k].num, x[k].den) for k in ("flagged", "changed", "changed_and_accepted")] for s, x in found.items()}
    assert got["bahi"] == [(24, 24), (0, asks), (0, asks)]
    assert got["ocr_rules"] == [(0, 24), (asks, asks), (asks, asks)]
    assert got["ocr_rules_checked"] == [(0, 24), (asks, asks), (0, asks)]     # changed, but held for a person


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


def _build(values, hardware="A"):
    results = {d: result(d, invoice_total=v) for d, v in values.items()}
    cells = [c for d in values for c in M.score_bill(entry(d, invoice_total=100), results[d])]
    lines = {d: M.LineScore(0, 0, 0, 0) for d in values}
    return Scored(list(values), {"bahi": cells}, {"bahi": lines}, {"bahi": results}, run={"hardware": hardware})


def test_builds_are_compared_in_every_pair_on_shared_bills():
    right = {f"b{i}": 100 for i in range(8)}
    scored = {"m-bf16": _build(right), "m-8bit": _build(right | {"extra": 1}), "m-4bit": _build(dict.fromkeys(right, 7), "B")}
    seconds = {"m-bf16": dict.fromkeys(right, 9.0), "m-8bit": dict.fromkeys([*right, "extra"], 5.0), "m-4bit": dict.fromkeys(right, 3.0)}
    x = compare_scored(scored, seconds)
    assert x["bills"] == 8 and x["left_out"] == ["extra"]
    assert [(p["first"], p["second"]) for p in x["pairs"]] == [("m-8bit", "m-bf16"), ("m-4bit", "m-bf16"), ("m-4bit", "m-8bit")]
    same, worse, _ = x["pairs"]
    assert same["values_differ"] == 0 and same["measures"]["reading"].differing == 0
    assert same["seconds"].value == -4.0                          # 5 s against 9 s on the same machine
    assert worse["seconds"] is None                               # another machine says nothing about precision
    assert worse["values_differ"] == 8 and worse["measures"]["reading"].value == -1 and worse["measures"]["reading"].shown
    assert worse["measures"]["silent"].value == pytest.approx(1 / len(FIELD_NAMES))
    assert x["builds"]["m-4bit"]["seconds_mean"] == 3.0
    assert compare_scored({"m-4bit": scored["m-4bit"]}, seconds) is None


def test_precision_is_read_from_the_name():
    names = ["patram1.5-7b-mlx-4bit", "patram1.5-7b-bf16-vllm", "patram1.5-7b-mlx-8bit", "patram"]
    assert [bits(n) for n in names] == [4, 16, 8, 0]


# --- The command, end to end, with a stub model ---------------------------------------------

FIXTURES = Path(__file__).parent / "fixtures" / "manifest.jsonl"
def _tiny_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), "white").save(buf, "PNG")
    return buf.getvalue()


PNG = _tiny_png()


def stub_call(self, images, prompt, max_tokens):
    if "fx-002" in prompt and "crash" in prompt:
        raise RuntimeError("boom")
    return Response(json.dumps({"invoice_total": "1,180.00"}), 2.0, 10, 5, "stop", None)


def stub_extract(prompt):
    def extract_bill(client, doc_id, corpus, images, *, fields, lines, every_page):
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
    readings = {f: [Reading("p1", State.PRESENT, "1,180.00", 118000) if f == "invoice_total" else Reading("p1", State.ABSENT)]
                for f in fields}
    return Extraction(doc_id, corpus, "tesseract-0", readings, [LinesReading("p1", [])] if lines else [],
                      calls=[CallInfo("p1", 0.5, 0, 0, "stop", replay)])


def frozen(state):
    return {"state": state, "commit": "abc", "changed": [] if state == "matches" else ["bahi/normalise.py"], "refrozen": []}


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
    monkeypatch.setattr(cli, "UNFROZEN", tmp_path / "unfrozen")
    monkeypatch.setattr(freeze, "status", lambda: frozen("matches"))
    docs = [BenchDoc(f"r{i}", [PNG], {"invoice_total": label}) for i, label in enumerate(["1180.00", "7.00", None])]
    mini = Benchmark("mini", "CC0", "https://example.org", ("invoice_total",), False,
                     {"invoice_total": lambda s: s.replace(",", "")}, lambda n, seed: docs[:n])
    return SimpleNamespace(root=tmp_path, args={"manifest": manifest, "published": Paths(tmp_path / "results"),
                                                "benchmarks": {"mini": mini}})


def client(tmp_path, model_id=cli.DEFAULT_MODEL_ID):
    return PatramClient(model="m", model_id=model_id, cache_dir=tmp_path / "cache")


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
    assert {k: v for k, v in again.items() if not k.endswith(".png")} == {k: v for k, v in first.items() if not k.endswith(".png")}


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
    assert "scored as misses: Bahi 1, Patram, one pass 1, Patram, one pass + checks 1." in out


def test_a_limited_run_leaves_published_files_alone(bench_and_stubs):
    root, args = bench_and_stubs.root, bench_and_stubs.args
    assert cli.main(["--split", "dev", "--limit", "1"], client=client(root), **args) == 0
    assert not (root / "results").exists() and (root / "scratch" / "raw").exists()


def test_test_data_is_refused_without_a_matching_freeze(bench_and_stubs, monkeypatch):
    root, args = bench_and_stubs.root, bench_and_stubs.args
    for state in ("missing", "changed"):
        monkeypatch.setattr(freeze, "status", lambda s=state: frozen(s))
        for argv in (["--split", "test"], ["--split", "dev", "--only", "mini"]):
            with pytest.raises(SystemExit, match="Refusing to read test data"):
                cli.main(argv, client=client(root), **args)
    assert cli.main(["--split", "dev"], client=client(root), **args) == 0


def test_a_replay_after_the_freeze_changed_is_not_published(bench_and_stubs, monkeypatch, capsys):
    root, args = bench_and_stubs.root, bench_and_stubs.args
    argv = ["--split", "dev", "--only", "target,mini"]
    assert cli.main(argv, client=client(root), **args) == 0
    published = {p: p.read_bytes() for p in (root / "results").rglob("*") if p.is_file()}
    monkeypatch.setattr(freeze, "status", lambda: frozen("changed"))
    capsys.readouterr()
    assert cli.main(["--replay", *argv], **args) == 0
    out = capsys.readouterr().out
    assert "bahi/normalise.py" in out.splitlines()[0] and "NOT THE PUBLISHED RESULT" in out
    assert {p: p.read_bytes() for p in (root / "results").rglob("*") if p.is_file()} == published
    assert (root / "unfrozen" / "tables").exists()


def test_two_builds_are_replayed_and_compared(bench_and_stubs, capsys):
    root, args = bench_and_stubs.root, bench_and_stubs.args
    other = "patram1.5-7b-mlx-8bit"
    for model_id in (other, cli.DEFAULT_MODEL_ID):
        assert cli.main(["--split", "dev", "--hardware", "a laptop"], client=client(root, model_id), **args) == 0
    assert recorded_builds(args["published"], "dev") == [other, cli.DEFAULT_MODEL_ID]
    capsys.readouterr()
    assert cli.main(["--replay", "--split", "dev"], **args) == 0
    out = capsys.readouterr().out
    assert out.count("0 differ from the committed ones") == 2 and "### What precision changes" in out
    assert "official BF16 weights have not been run" in out and "a laptop" in out
    summary = json.loads((root / f"results/tables/{cli.DEFAULT_MODEL_ID}-dev/summary.json").read_text())
    assert summary["quantisation"]["bills"] == 2 and summary["quantisation"]["pairs"][0]["values_differ"] == 0
    one_pass = summary["quantisation"]["one_pass"]
    assert list(one_pass["builds"]) == [other, cli.DEFAULT_MODEL_ID] and one_pass["pairs"][0]["critical"]["value"] == 0
    assert "one plain Patram pass with each build" in out


def test_each_system_is_decided_with_its_own_thresholds(bench_and_stubs, monkeypatch):
    used = []
    monkeypatch.setattr("bahi.verify.decide", lambda x, policy=None, as_of=None: used.append((policy, len(x.calls))) or stub_decide(x))
    corpus = Corpus("dev", [Doc("fx-001", lambda: [PNG])])
    policy = {s: s for s in ("bahi", "patram_single_pass_checked", "ocr_rules_checked")}
    results, _ = read_document(client(bench_and_stubs.root), corpus.docs[0], corpus, policy, False, bench_and_stubs.root)
    assert used == [("bahi", 2), ("patram_single_pass_checked", 1), ("ocr_rules_checked", 1)]    # Bahi alone sees pass two
    assert {s: r.system for s, r in results.items()} == {s: s for s in SYSTEMS}


def test_every_benchmark_gets_its_tables_without_special_cases(tmp_path):
    """All of benchmarks.ALL at once, from labels: Bahi flags every planted instruction, the OCR baseline obeys it."""
    paths, attacks = Paths(tmp_path), ALL["indian_gst_injection"].attacks()
    for name, bench in ALL.items():
        docs = bench.load(24, 7)
        by_system = {s: [_reads(d, bench) for d in docs] for s in SYSTEMS}
        if bench.attacks:
            by_system["ocr_rules"] = [_reads(d, bench, attacks[d.doc_id]["obeyed"]) for d in docs]
            for r in by_system["bahi"]:
                r.bill_reasons = [Reason.INJECTION_SUSPECTED]
        _write_run(paths, "m", name, by_system, documents=len(docs))
    summary, _ = summarise(paths, "m", "test", FIXTURES, ALL, list(ALL), frozen("matches"))
    assert summary["not_scored"] == {} and set(summary["benchmarks"]) == set(ALL)
    tables = {t.name: t for t in render(summary)}
    for name, bench in ALL.items():
        assert {f"benchmark_{name}", f"benchmark_{name}_trust", f"benchmark_{name}_paired"} <= set(tables)
        assert (f"benchmark_{name}_lines" in tables) == bench.has_lines
    assert all(t.markdown().count("commit abc") == 1 for t in tables.values())        # each says what was frozen
    bahi, ocr = 4 + SYSTEMS.index("bahi"), 4 + SYSTEMS.index("ocr_rules")
    rows = {(r[0], r[2]): r for r in tables["instructions"].rows}
    flagged = "Flagged as carrying an instruction"
    assert [rows[n, flagged][1] for n in ALL] == ["no", "no", "no", "yes"]
    assert [rows[n, flagged][bahi].num for n in ALL] == [0, 0, 0, 24]                 # no false alarm on the other sets
    changed = rows["indian_gst_injection", "A value came out as the instruction asked"]
    assert changed[bahi].num == 0 and changed[ocr].num == changed[3] == changed[ocr].den > 0


def test_a_server_that_only_says_patram_must_be_named(bench_and_stubs, monkeypatch):
    """The official launch script calls every precision "patram"; under one name their answers would mix."""
    monkeypatch.setattr(PatramClient, "_only_model", lambda self: "patram")
    with pytest.raises(SystemExit, match="--model-id"):
        cli.main(["--split", "dev"], **bench_and_stubs.args)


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
    assert freeze.status(tmp_path) == {"state": "changed", "commit": "c0ffee", "refrozen": [],
                                       "changed": ["bahi/extract/new.py", "bahi/verify/policy.json"]}
    with pytest.raises(SystemExit):
        freeze.freeze(tmp_path)
    write_text(tmp_path / "results/records/m/dev.run.json", "{}")            # development runs do not count
    assert freeze.freeze(tmp_path, "threshold bug")["history"][0]["reason"] == "first freeze"
    write_text(tmp_path / "results/records/m/test.run.json", "{}")
    freeze.freeze(tmp_path, "parser crash")
    assert freeze.status(tmp_path)["refrozen"] == [{"reason": "threshold bug", "after_test_data": False},
                                                   {"reason": "parser crash", "after_test_data": True}]


def test_a_photographed_bill_with_a_missing_page_is_left_out(tmp_path, capsys):
    from bahi.eval.runner import SETS, target_corpus

    source = SETS["photo"].manifest
    (tmp_path / "manifest.jsonl").write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "photo-01-p1.jpg").write_bytes(b"x")       # page 2 is missing
    (tmp_path / "photo-02.jpg").write_bytes(b"x")
    assert [d.doc_id for d in target_corpus(tmp_path / "manifest.jsonl", "photo").docs] == ["photo-02"]
    assert "photo-01 is left out: there is no photo photo-01-p2.jpg" in capsys.readouterr().out


def test_a_replay_on_another_computer_is_the_same_but_for_rounding_and_seconds():
    from bahi.eval.runner import _same
    old = {"fields": {"cgst": {"value": "90.00", "trust": 0.9970344060868945}}, "seconds": 19.3, "errors": []}
    assert _same(old, {**old, "seconds": 13.0, "fields": {"cgst": {"value": "90.00", "trust": 0.9970344060868946}}})
    assert not _same(old, {**old, "fields": {"cgst": {"value": "90.01", "trust": 0.9970344060868945}}})
    assert not _same(old, {**old, "fields": {"cgst": {"value": "90.00", "trust": 0.9970}}})
    assert not _same(old, {**old, "errors": ["x"]})
