from collections import Counter

import pytest

from bahi import gstin
from bahi import normalise as N
from data.gen import bill as B
from data.gen import validate as V
from data.gen.plan import CASES, HELD_OUT, schedule
from data.gen.words import amount_words, grouped

SEEDS = (20261228, 1, 7)


def entry(seed, split, index, slot):
    b = B.build(seed, split, index, slot)
    return V.ManifestEntry(f"{split}-{index:03d}", split, slot.layout, slot.degradation, slot.case_type, [],
                           b.truth(), b.line_items(), b.expected_reasons, b.expected_flagged,
                           held_out_layout=slot.layout in HELD_OUT, severity=slot.severity, seed=seed, note=b.note)


def test_grouping_and_words():
    assert grouped(1234567850) == "1,23,45,678.50" and grouped(50000) == "500.00"
    for paise in (100, 50050, 10_205_000, 123_456_789, 1_00_00_000_00):
        assert N.words_paise(amount_words(paise, "Indian Rupees")) == paise


@pytest.mark.parametrize("split,count", [("dev", 60), ("test", 120)])
def test_schedule(split, count):
    slots = schedule(20261228, split, count)
    assert schedule(20261228, split, 10) == slots[:10]
    cases = Counter(s.case_type for s in slots if s.case_type != "clean")
    assert sum(cases.values()) == count // 4
    if split == "test":
        assert all(cases[c] >= 2 for c in CASES)
    else:
        assert not any(s.layout in HELD_OUT for s in slots)
    assert sum(s.pages == 2 for s in slots) == (3 if split == "dev" else 6)
    assert all((s.severity == "none") == (s.degradation == "clean") for s in slots)
    for n in range(10, count + 1):
        severities = Counter(s.severity for s in slots[:n])
        assert abs(severities["mild"] - severities["hard"]) <= 2
    for case in CASES:
        hit = [s for s in slots if s.case_type == case]
        assert len(hit) < 2 or (len({s.layout for s in hit}) > 1 and len({s.degradation for s in hit}) > 1), case
    assert {s.variant for s in slots if s.case_type == "not_an_invoice"} == {"challan", "quotation"}


def test_built_bills_follow_the_rules():
    for seed in SEEDS:
        for split, count in (("dev", 60), ("test", 120)):
            for index, slot in enumerate(schedule(seed, split, count)):
                e = entry(seed, split, index, slot)
                problems = V.check_truth(e) + V.check_sums(e) + V.check_parties(e) + V.check_case(e)
                assert not problems, (seed, e.doc_id, slot, problems)


def test_same_seed_same_bill():
    slot = schedule(5, "test", 1)[0]
    assert entry(5, "test", 0, slot).to_json() == entry(5, "test", 0, slot).to_json()


def test_gstins_cannot_belong_to_a_business():
    import random

    value = B.make_gstin(random.Random(0), "29")
    assert gstin.valid(value) and value[5] == "Z"


def test_validator_catches_a_wrong_total():
    slot = schedule(20261228, "dev", 8)[0]
    e = entry(20261228, "dev", 0, slot)
    e.truth["invoice_total"].value += 100
    e.truth["invoice_total"].raw = grouped(e.truth["invoice_total"].value)
    assert V.check_sums(e)
