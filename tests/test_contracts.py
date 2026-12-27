import json

import pytest

from bahi import gstin
from bahi import normalise as N
from bahi.client import CallTag, PatramClient, Recorder, ReplayClient, ReplayMiss, Response, Token, UnnamedBuild
from bahi.schemas import BillResult, read_manifest


@pytest.mark.parametrize("text,paise", [
    ("₹ 1,23,456.50", 12345650), ("Rs. 500/-", 50000), ("0.00", 0), ("-0.40", -40), ("(0.40)", -40), ("(-) 0.40", -40),
    ("(+) 0.40", 40), ("1234", 123400), (1234.5, 123450), ("NA", None), ("", None), (None, None), ("12 34 x", None), ("0.40-", -40),
])
def test_amount(text, paise):
    assert N.amount_paise(text) == paise


@pytest.mark.parametrize("text,iso", [
    ("05/04/2026", "2026-04-05"), ("5-Apr-26", "2026-04-05"), ("2026-04-05", "2026-04-05"), ("05.04.26", "2026-04-05"),
    ("April 5, 2026", "2026-04-05"), ("5th April 2026", "2026-04-05"), ("31/02/2026", None), ("hello", None), ("05 / 04 / 2026", "2026-04-05"),
])
def test_date(text, iso):
    assert N.iso_date(text) == iso


@pytest.mark.parametrize("text,code", [
    ("Karnataka (29)", "29"), ("29-Karnataka", "29"), ("29", "29"), ("KARNATAKA", "29"), ("State Code: 07", "07"), ("9", "09"),
    ("Jammu & Kashmir", "01"), ("Tamil Nadu, Code: 33", "33"), ("Atlantis", None), ("99", None), ("Andhra Pradesh (37)", "37"),
])
def test_state(text, code):
    assert N.state_code(text) == code


@pytest.mark.parametrize("text,code", [
    ("Karnataka (27)", None), ("27-Karnataka", None), ("State: Karnataka, Code: 27", None),      # name and code disagree
    ("Karnataka (29)", "29"), ("29-Karnataka", "29"), ("State: Karnataka, Code: 29", "29"),
    ("Andhra Pradesh (28)", "37"), ("Andhra Pradesh (37)", "37"),                                # its code before 2014
    ("Karnataka 560027", "29"),                                                                  # a PIN code is no state code
])
def test_a_state_beside_another_states_code_is_unreadable(text, code):
    assert N.state_code(text) == code


@pytest.mark.parametrize("text,paise", [
    ("Rupees One Lakh Two Thousand and Fifty Only", 10205000), ("INR Twelve Thousand Three Hundred Forty Five Only", 1234500),
    ("Rupees Five Hundred and Fifty Paise Only", 50050), ("Rupees Ten and Paise Fifty Only", 1050), ("Nonsense words", None),
    ("Rupees Twenty One Thousand Two Hundred Thirty Five and Forty Two Paise Only", 2123542), ("One Crore Rupees", 1000000000),
    ("Rupees Seventy and Forty Eight Only", None), ("Rupees Twenty Five Hundred Only", 250000), ("Five Nine", None),
])
def test_words(text, paise):
    assert N.words_paise(text) == paise


def test_other_normalisers():
    assert N.gstin("GSTIN: 29 abcde 1234f 1z5") == "29ABCDE1234F1Z5"
    assert N.invoice_number(" inv / 0042 ") == "INV/0042"
    assert N.name("M/s. Sharma & Sons Private Limited") == N.name("SHARMA AND SONS PVT. LTD.")
    assert N.decimal_str("18.0 %") == "18" and N.decimal_str("2.50") == "2.5" and N.decimal_str("100") == "100"
    assert N.doc_type("Delivery Challan") == "other" and N.doc_type("TAX INVOICE") == "tax_invoice"


def test_gstin_vector():
    assert gstin.valid("27AAPFU0939F1ZV")          # widely published specimen
    assert not gstin.valid("27AAPFU0939F1ZW")


def test_fixtures_round_trip():
    for e in read_manifest("tests/fixtures/manifest.jsonl"):
        assert type(e).from_json(e.to_json()) == e
    for line in open("tests/fixtures/results.jsonl"):
        assert BillResult.from_json(BillResult.from_json(line).to_json()) == BillResult.from_json(line)


def test_a_server_that_does_not_name_its_build_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(PatramClient, "_only_model", lambda self: "patram")
    with pytest.raises(UnnamedBuild):
        PatramClient(cache_dir=tmp_path)
    assert PatramClient(model_id="patram1.5-7b-bf16-vllm", cache_dir=tmp_path).model == "patram"


def test_cache_record_replay(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(PatramClient, "_call", lambda self, i, p, m: calls.append(p) or Response(
        '{"a": "12"}', 1.0, 10, 3, "stop", [Token('{"a": "', -0.01), Token("12", -0.5), Token('"}', 0.0)]))
    rec = Recorder(tmp_path / "raw")
    c = PatramClient(model="m", model_id="m-4bit", cache_dir=tmp_path / "cache", recorder=rec)
    tag = CallTag("dev", "d1", "p1")
    first, second = c.read([b"img"], "q", 10, tag), c.read([b"img"], "q", 10, tag)
    assert len(calls) == 1 and not first.cached and second.cached and first.text == second.text
    assert first.span_confidence(7, 9) == pytest.approx(0.6065, abs=1e-3)
    rec.write()
    replay = ReplayClient("m-4bit", tmp_path / "raw")
    assert replay.read([b"other bytes"], "q", 10, tag).text == first.text
    with pytest.raises(ReplayMiss):
        replay.read([b"img"], "changed", 10, tag)
    assert json.loads((tmp_path / "raw/m-4bit/dev.jsonl").read_text())["pass_id"] == "p1"
