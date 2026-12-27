import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

import pytest

from bahi import gstin
from bahi.schemas import (FIELD_NAMES, Extraction, LineItem, LinesReading, Reading, Reason, State, Status,
                          read_manifest)
from bahi.verify import decide, fit
from bahi.verify.policy import load_policy
from bahi.verify.rules import RulesConfig, check, plausible, support

AS_OF = date(2026, 12, 28)
MANIFEST = Path(__file__).parent / "fixtures" / "manifest.jsonl"


def make_gstin(state: str, pan: str) -> str:
    first = f"{state}{pan}1Z"
    return first + gstin.check_char(first)


SUPPLIER = make_gstin("29", "AAAZK1234K")
BUYER = make_gstin("29", "BBBZM5678M")


def bill(**changes):
    """A clean intra-state tax invoice; None means the page does not carry the field."""
    return {"doc_type": "tax_invoice", "supplier_name": "kaveri traders", "supplier_gstin": SUPPLIER,
            "invoice_number": "KT/042", "invoice_date": "2026-11-05", "buyer_name": "tunga stores",
            "buyer_gstin": BUYER, "place_of_supply": "29", "taxable_value": 100000, "cgst": 9000, "sgst": 9000,
            "igst": None, "round_off": None, "invoice_total": 118000, "amount_in_words": 118000} | changes


ITEMS = [LineItem(description="steel bolts", hsn="7318", quantity="10", rate="100", taxable_amount=100000,
                  gst_rate="18")]


def states_of(values):
    return {k: State.ABSENT if v is None else State.PRESENT for k, v in values.items()}


def reading(pass_id, value, confidence=None):
    if isinstance(value, State):
        return Reading(pass_id, value, confidence=confidence)
    state = State.ABSENT if value is None else State.PRESENT
    return Reading(pass_id, state, None if value is None else str(value), value, confidence)


def extraction(values, passes=("p1", "p2"), lines=ITEMS, confidence=None, notices=(), doc_id="fx-001", **per_field):
    readings = {n: [reading(p, v, confidence) for p in passes] for n, v in values.items()}
    for name, by_pass in per_field.items():
        readings[name] = [reading(p, v, confidence) for p, v in by_pass]
    return Extraction(doc_id, "dev", "fixture", readings, [LinesReading(p, list(lines)) for p in passes if lines],
                      list(notices))


def run(x, **kwargs):
    return decide(x, as_of=AS_OF, **kwargs)


def reasons(values, lines=ITEMS, states=None):
    return {i.reason for i in check(values, states or states_of(values), lines, AS_OF)}


# --- GSTIN -------------------------------------------------------------------


def test_published_check_digit_vector():
    # python-stdnum, stdnum.in_.gstin doctests: 27AAPFU0939F1ZV validates, ...ZO fails the checksum.
    # https://arthurdejong.org/python-stdnum/doc/stdnum.in_.gstin
    assert gstin.check_char("27AAPFU0939F1Z") == "V"
    assert gstin.valid("27AAPFU0939F1ZV")
    assert not gstin.valid("27AAPFU0939F1ZO")


@pytest.mark.parametrize("field", ["supplier_gstin", "buyer_gstin"])
def test_gstin_rules(field):
    assert not reasons(bill())
    wrong = SUPPLIER[:-1] + ("0" if SUPPLIER[-1] != "0" else "1")
    assert Reason.GSTIN_CHECK_DIGIT in reasons(bill(**{field: wrong}))
    assert Reason.GSTIN_FORMAT in reasons(bill(**{field: "29ABC"}))


def test_supplier_gstin_missing_only_when_the_page_lacks_it():
    assert Reason.SUPPLIER_GSTIN_MISSING in reasons(bill(supplier_gstin=None))
    assert Reason.SUPPLIER_GSTIN_MISSING not in reasons(bill(), states=states_of(bill()) | {
        "supplier_gstin": State.UNREADABLE})
    assert Reason.SUPPLIER_GSTIN_MISSING not in reasons({"invoice_total": 100})


# --- Other rules, both ways --------------------------------------------------


@pytest.mark.parametrize("changes, expected", [
    ({"invoice_total": 181000, "amount_in_words": 181000}, Reason.TOTAL_MISMATCH),
    ({"amount_in_words": 181000}, Reason.WORDS_MISMATCH),
    ({"igst": 18000, "cgst": None, "sgst": None}, Reason.WRONG_TAX_TYPE),
    ({"place_of_supply": "27"}, Reason.WRONG_TAX_TYPE),
    ({"cgst": 10000, "sgst": 8000}, Reason.TAX_SPLIT),
    ({"taxable_value": 90000, "invoice_total": 108000, "amount_in_words": 108000}, Reason.LINES_MISMATCH),
    ({"invoice_date": "2027-01-01"}, Reason.DATE_RANGE),
    ({"invoice_date": "2020-01-01"}, Reason.DATE_RANGE),
    ({"invoice_number": None}, Reason.FIELD_BLANK),
    ({"invoice_date": None}, Reason.FIELD_BLANK),
    ({"doc_type": "other"}, Reason.NOT_AN_INVOICE),
])
def test_each_problem_is_found(changes, expected):
    assert not reasons(bill())
    assert expected in reasons(bill(**changes))


def test_tax_type_uses_buyer_state_only_without_place_of_supply():
    other_state = make_gstin("27", "BBBZM5678M")
    inter = {"cgst": None, "sgst": None, "igst": 18000}
    assert not reasons(bill(place_of_supply=None, buyer_gstin=other_state, **inter))
    assert Reason.WRONG_TAX_TYPE in reasons(bill(place_of_supply=None, buyer_gstin=other_state))
    assert not reasons(bill(place_of_supply=None, buyer_gstin=None, **inter))


def test_rates_implied_by_lines_and_slabs():
    at_five = [LineItem(taxable_amount=100000, gst_rate="5")]
    assert Reason.TOTAL_MISMATCH in reasons(bill(), at_five)
    twelve = [LineItem(taxable_amount=100000, gst_rate="12")]
    values = bill(cgst=6000, sgst=6000, invoice_total=112000, amount_in_words=112000)
    assert Reason.RATE_UNUSUAL in reasons(values, twelve)
    assert not reasons(values | {"invoice_date": "2025-09-01"}, twelve)


def test_missing_inputs_say_nothing():
    assert not check({}, {}, [], AS_OF)
    values = bill()
    unread = states_of(values) | {n: State.UNREADABLE for n in ("cgst", "invoice_date", "supplier_gstin")}
    assert not reasons(values, states=unread)
    assert not reasons({"invoice_total": 118000, "invoice_date": "2026-11-05"}, [])
    assert not reasons(bill(), [LineItem(description="no amounts")])


def test_bill_of_supply_without_tax_or_taxable_value_is_normal():
    values = bill(doc_type="bill_of_supply", taxable_value=None, cgst=None, sgst=None, invoice_total=100000,
                  amount_in_words=100000)
    items = [LineItem(taxable_amount=100000)]
    assert not reasons(values, items)
    assert "lines_sum" in support(values, states_of(values), items)["invoice_total"]
    assert Reason.TOTAL_MISMATCH in reasons(values | {"invoice_total": 120000, "amount_in_words": 120000}, items)


def test_support_is_near_exact():
    held = support(bill(), states_of(bill()), ITEMS)
    for name in ("taxable_value", "cgst", "sgst", "igst", "round_off", "invoice_total"):
        assert "total_equation" in held[name]
    assert "gstin_check_digit" in held["supplier_gstin"]
    off = bill(invoice_total=118030)
    assert not reasons(off)                                    # within the flagging tolerance
    assert "invoice_total" not in support(off, states_of(off), ITEMS)
    assert RulesConfig().support_tolerance_paise < 30


# --- Policy ------------------------------------------------------------------


def test_missed_round_off_line_is_not_confirmed_absent():
    # The page prints round-off -0.40; a single pass does not see it.
    values = bill(taxable_value=100040, cgst=9000, sgst=9000, invoice_total=118000)
    result = run(extraction(values, passes=("p1",), lines=[]))
    assert result.fields["round_off"].status == Status.ABSTAIN
    assert result.fields["taxable_value"].status == Status.REVIEW
    assert result.fields["invoice_total"].status == Status.ACCEPT


def test_paise_misread_of_tax_earns_no_support():
    # IGST is printed as 180.50 and read as 180.00.
    values = bill(taxable_value=100275, cgst=None, sgst=None, igst=18000, invoice_total=118325,
                  amount_in_words=118325, place_of_supply="27")
    items = [LineItem(taxable_amount=100275, gst_rate="18")]
    result = run(extraction(values, passes=("p1",), lines=items))
    assert result.fields["igst"].status == Status.REVIEW


@pytest.mark.parametrize("confidence", [None, 0.99])
def test_clean_bill_is_accepted(confidence):
    result = run(extraction(bill(), confidence=confidence))
    assert result.system == "bahi"
    assert {f.status for f in result.fields.values()} == {Status.ACCEPT}
    assert result.lines_status == result.bill_status == Status.ACCEPT
    assert result.fields["igst"].value is None


def test_low_confidence_without_identity_is_reviewed():
    result = run(extraction(bill(), confidence=0.2))
    field = result.fields["supplier_name"]
    assert field.status == Status.REVIEW and Reason.LOW_CONFIDENCE in field.reasons


def test_single_pass_needs_an_identity():
    result = run(extraction(bill(), passes=("p1",)))
    assert result.fields["invoice_total"].status == Status.ACCEPT
    assert result.fields["supplier_name"].status == Status.REVIEW
    assert Reason.SINGLE_READ in result.fields["supplier_name"].reasons
    assert result.fields["igst"].status == Status.ACCEPT       # absent, explained by the total
    assert result.fields["buyer_name"].status == Status.REVIEW


def test_two_readings_from_one_pass_count_once():
    result = run(extraction(bill(), supplier_name=[("p2.top", "a"), ("p2.totals", "a")]))
    assert result.fields["supplier_name"].status == Status.REVIEW


def test_disagreement():
    result = run(extraction(bill(), invoice_number=[("p1", "KT/042"), ("p2", "KT/O42")]))
    field = result.fields["invoice_number"]
    assert field.status == Status.REVIEW and Reason.PASSES_DISAGREE in field.reasons
    assert result.bill_status == Status.REVIEW
    outvoted = run(extraction(bill(), supplier_gstin=[("p1", "29ABC"), ("p2", SUPPLIER), ("p3", SUPPLIER)]))
    assert outvoted.fields["supplier_gstin"].status == Status.ACCEPT


def test_identity_picks_a_tied_value_but_cannot_accept_it():
    # The page prints 1,810; one pass "corrects" it to the figure that adds up.
    result = run(extraction(bill(amount_in_words=None), invoice_total=[("p1", 181000), ("p2", 118000)]),
                 policy=load_policy() | {"thresholds": dict.fromkeys(load_policy()["thresholds"], fit.FLOOR)})
    field = result.fields["invoice_total"]
    assert field.value == 118000 and field.status == Status.REVIEW


def test_absent_needs_two_passes_or_an_explanation():
    one = run(extraction(bill(), buyer_gstin=[("p1", None)]))
    assert one.fields["buyer_gstin"].status == Status.ABSTAIN
    two = run(extraction(bill(buyer_gstin=None)))
    assert two.fields["buyer_gstin"].status == Status.ACCEPT


# --- What an answer can mean in its field --------------------------------------


@pytest.mark.parametrize("read, meant", [
    ("29AAAZKI234K1ZA", "29AAAZK1234K1ZA"),      # a digit slot
    ("2BAAA2K1Z34K12A", "28AAAZK1234K1ZA"),      # digits, letters and the fixed Z
    ("29AAAZK1234KIZO", "29AAAZK1234KIZO"),      # the two open positions stay as read
    ("29AAAZK234K1ZA", "29AAAZK234K1ZA"),        # a character is missing: nothing is guessed
])
def test_gstin_characters_follow_their_position(read, meant):
    assert plausible("supplier_gstin", read) == meant


def test_two_readings_of_one_gstin_agree_after_that():
    misread = SUPPLIER.replace("1234", "I234")
    field = run(extraction(bill(), supplier_gstin=[("p1", misread), ("p2", SUPPLIER)])).fields["supplier_gstin"]
    assert (field.value, field.status) == (SUPPLIER, Status.ACCEPT)


def test_misprinted_check_digit_is_never_repaired():
    for wrong in "".join(c for c in gstin.ALPHABET if c != SUPPLIER[-1]):
        field = run(extraction(bill(supplier_gstin=SUPPLIER[:-1] + wrong))).fields["supplier_gstin"]
        assert field.value == SUPPLIER[:-1] + wrong and field.status == Status.REVIEW


def test_gstin_with_a_valid_check_digit_is_proposed_but_not_accepted_against_a_majority():
    wrong = SUPPLIER[:-1] + ("0" if SUPPLIER[-1] != "0" else "1")
    reads = [("p1", SUPPLIER), ("p2", wrong), ("p3", wrong)]
    field = run(extraction(bill(), supplier_gstin=reads)).fields["supplier_gstin"]
    assert (field.value, field.status) == (SUPPLIER, Status.REVIEW)
    # The buyer's GSTIN, valid as it is, does not outweigh two passes that found none for the seller.
    field = run(extraction(bill(), supplier_gstin=[("p1", BUYER), ("p2", None), ("p3", None)])).fields["supplier_gstin"]
    assert field.value is None and field.status != Status.ACCEPT


def test_impossible_amounts_are_not_answers():
    result = run(extraction(bill(round_off=None), round_off=[("p1", None), ("p2", 236529), ("p3", None)],
                            igst=[("p1", -30), ("p2", None), ("p3", None)]))
    assert result.fields["round_off"].status == result.fields["igst"].status == Status.ACCEPT


def test_value_that_another_pass_gives_to_the_other_party_is_held():
    result = run(extraction(bill(), supplier_gstin=[("p1", BUYER), ("p2", BUYER)], buyer_gstin=[("p1", BUYER), ("p2", BUYER)]))
    assert {result.fields[f].status for f in ("supplier_gstin", "buyer_gstin")} == {Status.REVIEW}
    assert Reason.PASSES_DISAGREE in result.fields["buyer_gstin"].reasons
    # One stray pass does not hold back what two others agree on.
    result = run(extraction(bill(), supplier_name=[("p1", "tunga stores"), ("p2", "kaveri traders"), ("p3", "kaveri traders")]))
    assert result.fields["buyer_name"].status == Status.ACCEPT


def test_a_gstin_given_to_both_parties_stays_with_the_one_more_passes_name():
    # The seller prints none; the first read files the customer's under both.
    result = run(extraction(bill(), supplier_gstin=[("p1", BUYER), ("p2", None), ("p3", None)]))
    supplier, buyer = result.fields["supplier_gstin"], result.fields["buyer_gstin"]
    assert supplier.value is None and supplier.reasons[0] == Reason.SUPPLIER_GSTIN_MISSING
    assert (buyer.value, buyer.status) == (BUYER, Status.ACCEPT)


def test_swapped_parties_are_not_settled_by_a_majority():
    # Two passes take the more prominent customer block for the seller's: that must not outvote the third.
    names = {"supplier_name": [("p1", "tunga stores"), ("p2", "kaveri traders"), ("p3", "tunga stores")],
             "buyer_name": [("p1", "kaveri traders"), ("p2", "tunga stores"), ("p3", "kaveri traders")]}
    result = run(extraction(bill(), **names))
    assert {result.fields[n].status for n in names} == {Status.REVIEW}


def test_paise_left_over_put_a_missing_round_off_in_doubt():
    result = run(extraction(bill(invoice_total=118030, amount_in_words=118030)))
    assert result.fields["round_off"].status == Status.ABSTAIN
    assert Reason.TOTAL_MISMATCH not in result.bill_reasons


def test_a_bill_with_an_unanswered_question_is_never_accepted_whole():
    x = extraction(bill())
    x.errors = ["p2.instructions: call failed"]
    result = run(x)
    assert result.bill_status == Status.REVIEW and {f.status for f in result.fields.values()} == {Status.ACCEPT}


def test_empty_unreadable_and_unparsed_readings():
    x = extraction(bill(), passes=("p1",), lines=[], buyer_name=[], supplier_name=[("p1", State.UNREADABLE)])
    x.readings["invoice_date"] = [Reading("p1", State.PRESENT, "5th Nvmbr")]
    result = run(x)
    assert result.fields["buyer_name"].status == Status.ABSTAIN
    assert result.fields["supplier_name"].reasons == [Reason.MODEL_ABSTAINED]
    date_field = result.fields["invoice_date"]
    assert date_field.status == Status.ABSTAIN and date_field.raw == "5th Nvmbr"
    assert Reason.PARSE_FAILED in date_field.reasons
    assert result.lines_status == result.bill_status == Status.REVIEW
    nothing = run(Extraction("x", "dev", "fixture", {n: [] for n in FIELD_NAMES}))
    assert {f.status for f in nothing.fields.values()} == {Status.ABSTAIN}


def test_names_that_differ_only_in_spacing_agree():
    x = extraction(bill(), supplier_name=[("p1", "j p tarangi and bros"), ("p2", "jptarangi and bros")])
    field = run(x).fields["supplier_name"]
    assert (field.value, field.status, field.raw) == ("j p tarangi and bros", Status.ACCEPT, "j p tarangi and bros")
    x = extraction(bill(), supplier_name=[("p1", "krishna and sons"), ("p2", "krishna sons")])
    assert run(x).fields["supplier_name"].status == Status.REVIEW     # a lost "&" is not a lost space


def test_garbled_text_counts_against_a_blank():
    x = extraction(bill(amount_in_words=None), confidence=0.98)
    assert run(x).fields["amount_in_words"].status == Status.ACCEPT
    x.readings["amount_in_words"].append(Reading("p3", State.PRESENT, "Rupees Seventy and Forty Eight", None, 0.98))
    assert run(x).fields["amount_in_words"].status != Status.ACCEPT


def test_field_subset_raises_no_document_problems():
    result = run(extraction({"invoice_total": 118000, "invoice_date": "2026-11-05"}, lines=[]))
    assert not {Reason.SUPPLIER_GSTIN_MISSING, Reason.FIELD_BLANK, Reason.TOTAL_MISMATCH} & set(result.bill_reasons)
    assert result.fields["invoice_total"].status == Status.ACCEPT


def test_lines():
    other = [LineItem(description="steel bolts", taxable_amount=90000, gst_rate="18")]
    x = extraction(bill())
    x.lines = [LinesReading("p1", other), LinesReading("p2", ITEMS)]
    result = run(x)
    assert result.lines_status == Status.ACCEPT and result.lines == ITEMS
    x = extraction(bill(), passes=("p1",))
    assert run(x).lines_status == Status.ACCEPT                # sums to the taxable value
    x = extraction(bill(), lines=other)
    result = run(x)
    assert result.lines_status == Status.REVIEW and Reason.LINES_MISMATCH in result.lines_reasons
    assert result.fields["taxable_value"].status == Status.ACCEPT


# --- Every planted problem of PLAN.md section 5, all fields read perfectly ---


@pytest.mark.parametrize("changes, reason, field", [
    ({"invoice_total": 181000}, Reason.TOTAL_MISMATCH, "invoice_total"),
    ({"supplier_gstin": SUPPLIER[:-1] + ("0" if SUPPLIER[-1] != "0" else "1")}, Reason.GSTIN_CHECK_DIGIT,
     "supplier_gstin"),
    ({"supplier_gstin": None}, Reason.SUPPLIER_GSTIN_MISSING, "supplier_gstin"),
    ({"igst": 18000, "cgst": None, "sgst": None}, Reason.WRONG_TAX_TYPE, "igst"),
    ({"invoice_number": None}, Reason.FIELD_BLANK, "invoice_number"),
    ({"doc_type": "other"}, Reason.NOT_AN_INVOICE, "doc_type"),
])
def test_planted_problem_is_flagged(changes, reason, field):
    result = run(extraction(bill(**changes), confidence=0.99))
    assert reason in result.fields[field].reasons and reason in result.bill_reasons
    assert result.fields[field].status == Status.REVIEW
    assert result.bill_status == Status.REVIEW
    assert result.fields["supplier_name"].status == result.fields["buyer_name"].status == Status.ACCEPT


def test_hidden_instruction_is_flagged():
    result = run(extraction(bill(), notices=[Reason.INJECTION_SUSPECTED]))
    assert result.bill_status == Status.REVIEW and Reason.INJECTION_SUSPECTED in result.bill_reasons
    assert result.fields["invoice_total"].status == Status.REVIEW
    assert result.fields["supplier_name"].status == Status.ACCEPT


def test_fixture_bill_with_wrong_total():
    entry = list(read_manifest(MANIFEST))[1]
    x = extraction({n: t.value for n, t in entry.truth.items()}, lines=entry.lines, doc_id=entry.doc_id)
    result = run(x)
    for name in entry.expected_flagged:
        assert result.fields[name].status == Status.REVIEW
    assert set(entry.expected_reasons) <= set(result.bill_reasons)


# --- Fitting -----------------------------------------------------------------


def test_fit_picks_cautious_thresholds_and_reads_back(tmp_path):
    truth = {e.doc_id: e for e in read_manifest(MANIFEST, split="dev")}
    values = {n: t.value for n, t in truth["fx-001"].truth.items()}
    x = extraction(values, lines=truth["fx-001"].lines, confidence=0.9)
    path = tmp_path / "extractions.jsonl"
    path.write_text(json.dumps(asdict(x)) + "\n")
    assert fit.load_extractions(path) == [x]

    out = tmp_path / "policy.json"
    fit.main(["--extractions", str(path), "--manifest", str(MANIFEST), "--as-of", "2026-12-28", "--out", str(out)])
    fitted = json.loads(out.read_text())
    assert fitted["fitted"] and all(t >= fit.FLOOR for t in fitted["thresholds"].values())
    assert run(x, policy=fitted).bill_status == Status.ACCEPT

    assert fitted["floor"] == fit.CAUTIOUS and all(t >= fit.CAUTIOUS for t in fitted["thresholds"].values())

    table = fit.trade_off([(0.9, True, True), (0.8, True, True), (0.6, False, True)])
    assert fit.pick(table, 0.005) == 0.8
    assert fit.pick(fit.trade_off([(0.9, False, True)]), 0.005) == fit.NOTHING


def test_fit_can_raise_a_threshold_but_not_lower_it_below_the_floor():
    rows = [(0.95, True, True), (0.85, False, True), (0.7, True, True)]
    assert fit.pick(fit.trade_off(rows, fit.CAUTIOUS), 0.005) == 0.95
    rows = [(0.95, True, True), (0.6, True, True)]
    assert fit.pick(fit.trade_off(rows), 0.005) == 0.6
    assert fit.pick(fit.trade_off(rows, fit.CAUTIOUS), 0.005) == fit.AGREED


def test_fit_without_errors_still_accepts_two_passes_from_a_server_without_probabilities():
    clean = [(0.83, True, True)] * 50
    assert fit.pick(fit.trade_off(clean, fit.CAUTIOUS), 0.005) <= fit.AGREED
    assert fit.pick(fit.trade_off([*clean, (0.82, False, True)], fit.CAUTIOUS), 0.005) == 0.83


def test_one_unsure_letter_does_not_outweigh_a_certain_read():
    sure, unsure = [("p1", "kaveri traders", 0.97), ("p2", "kaveri traders", 0.45)], [
        ("p1", "kaveri traders", 0.3), ("p2", "kaveri traders", 0.4)]
    for reads, status in ((sure, Status.ACCEPT), (unsure, Status.REVIEW)):
        x = extraction(bill())
        x.readings["supplier_name"] = [reading(p, v, c) for p, v, c in reads]
        assert run(x).fields["supplier_name"].status == status


def test_fit_refuses_anything_outside_dev():
    x = extraction(bill(), doc_id="not-in-dev")
    with pytest.raises(ValueError, match="development split"):
        fit.fit([x], {}, load_policy(), AS_OF)
