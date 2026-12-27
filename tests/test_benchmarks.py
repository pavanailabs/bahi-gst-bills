import pytest

from benchmarks import ALL, cord, fatura, indian_gst


@pytest.mark.parametrize("text", ["50.000", "50,000", "Rp 50.000", "Rp. 50,000", "@50000", "*50000", "50.000,00",
                                  "50,000.00", "50000,-"])
def test_rupiah_spellings_of_fifty_thousand(text):
    assert cord.amount(text) == 5_000_000


@pytest.mark.parametrize("text", ["5.000", "500.000", "50.00", "50.001", "-50.000"])
def test_rupiah_different_amounts_do_not_match(text):
    assert cord.amount(text) != cord.amount("50.000")


@pytest.mark.parametrize("text", ["50.0000", "1.000,000", "50 ribu", "46.636 46.636x", ""])
def test_rupiah_unreadable(text):
    assert cord.amount(text) is None


def test_quantity():
    assert {cord.quantity(t) for t in ["1", "1X", "1 x", "x1", "1.00"]} == {"1"}
    assert cord.quantity("x2") != cord.quantity("1x")
    assert cord.quantity("10") != cord.quantity("1")
    assert cord.quantity("2 of 3") is None


def test_taxable_value_only_when_subtotal_plus_tax_is_total():
    def taxable(sub_total, total="110.000"):
        return cord.labels({"total": {"total_price": total}, "sub_total": sub_total})[0]["taxable_value"]

    assert taxable({"subtotal_price": "100.000", "tax_price": "10.000"}) == "100.000"
    assert taxable({"subtotal_price": "110.000", "tax_price": "10.000"}) is None       # tax inclusive
    assert taxable({"subtotal_price": "100.000"}) is None
    assert taxable({"subtotal_price": "100.000", "tax_price": "10.000", "service_price": "0"}) is None


def test_cord_lines_include_sub_items():
    truth, lines = cord.labels({"menu": {"nm": "Tea", "cnt": "1", "sub": {"nm": "Ice", "price": "2.000"}}})
    assert truth["invoice_total"] is None
    assert lines == [{"description": "Tea", "quantity": "1"}, {"description": "Ice", "taxable_amount": "2.000"}]


def test_invoice_amount_drops_caption_and_currency_only():
    assert fatura.amount("TOTAL : 694.09 USD") == fatura.amount("694.09") == 69409
    assert fatura.amount("BALANCE DUE : 505.16 $") == fatura.amount("$505.16") == 50516
    assert fatura.amount("SUB_TOTAL : 700.94  USD") == 70094
    assert fatura.amount("TOTAL : 694.90 USD") != 69409
    assert fatura.amount("TAX 25.04 of 694.09") is None


def test_invoice_number():
    same = ["INVOICE # INV/30-14/832", "Invoice number INV/30-14/832", "INVOICE ID INV/30-14/832", "inv/30-14/832"]
    assert {fatura.invoice_number(t) for t in same} == {"INV/30-14/832"}
    assert fatura.invoice_number("INVOICE # 30-14/832") != "INV/30-14/832"
    assert fatura.invoice_number("INV/30-14/833") != "INV/30-14/832"
    assert fatura.invoice_number("NO12345") == "NO12345"


def test_party_and_gstin():
    assert fatura.party("Bill to:Andrea Mills\n1006 Ali Burg") == fatura.party("Andrea Mills") == "andrea mills"
    assert fatura.party("Buyer :Andrea Mill") != "andrea mills"
    assert fatura.party("1006 Ali Burg") != "andrea mills"
    assert fatura.gstin("(GSTIN: 12345670 00070007") == fatura.gstin("1234567000070007") == "1234567000070007"
    assert fatura.gstin("GSTIN/UIN: 09AAB") == fatura.gstin("GSTIN Code\n09AAB") == "09AAB"
    assert fatura.gstin("GSTIN 09AAB") != fatura.gstin("GSTIN 09AA8")


def test_amount_in_words():
    assert fatura.words("Total in words:  six hundred and ninet-\ny-four point zero nine") == 69409
    assert fatura.words("six hundred and ninety-four point zero nine") == 69409
    assert fatura.words("one hundred and-\neight point six") == 10860
    assert fatura.words("one hundred and thirty-\n-nine point eight five") == 13985
    assert fatura.words("seven hundred and f-\nifty point seven six") == 75076
    assert fatura.words("one hundred and eight point zero six") != fatura.words("one hundred and eight point six")
    assert fatura.words("one hundred point nine nine nine") is None


def test_fatura_dates_and_names():
    date, name = ALL["fatura"].normalise["invoice_date"], ALL["fatura"].normalise["supplier_name"]
    assert date("Invoice Date: 10-Sep-2016") == date("10/09/2016") == date("2016-09-10")
    assert date("10-Sep-2016") != date("09-Oct-2016")
    assert name("Berg, Ward and Wright") == name("BERG, WARD & WRIGHT")
    assert name("Berg, Ward and Wright") != name("Berg and Wright")


def test_buyer_named_twice_and_discounted_subtotal_are_left_out():
    block = {"text": "x"}
    truth = fatura.labels({"BUYER": block, "BILL_TO": block, "SUB_TOTAL": block, "DISCOUNT": block})
    assert truth["buyer_name"] is None and truth["taxable_value"] is None


@pytest.mark.parametrize("name", ["cord", "fatura"])
def test_replay_without_data_gives_the_same_sample_with_truth(name, monkeypatch, tmp_path):
    module = {"cord": cord, "fatura": fatura}[name]
    monkeypatch.setattr(module, "PATH", tmp_path / "missing")
    docs = ALL[name].load(100, 7)
    assert len({d.doc_id for d in docs}) == 100
    assert all(d.images == [] for d in docs) and sum(any(d.truth.values()) for d in docs) >= 90
    assert [d.doc_id for d in docs[:40]] == [d.doc_id for d in ALL[name].load(40, 7)]
    assert set(ALL[name].fields) == set(docs[0].truth)


def test_asking_for_too_many_fails():
    with pytest.raises(ValueError):
        ALL["cord"].load(101, 0)


# --- Indian GST invoices ---------------------------------------------------------

# Field -> (label as the dataset holds it, the same value as a page prints it, a different value).
GST_SPELLINGS = {
    "supplier_name": ("Om & Sons", "OM AND SONS", "Om Sons Traders"),
    "supplier_gstin": ("29STUCS5546P1ZJ", "GSTIN: 29STUCS5546P1ZJ", "29STUCS5546P1Z1"),
    "invoice_number": ("INV/25-26/0042", "inv/25-26/0042", "INV/25-26/42"),
    "invoice_date": ("2026-01-05", "05 Jan 2026", "2026-05-01"),
    "buyer_name": ("Sri Traders", "Sri Traders", "Sri Trader"),
    "buyer_gstin": ("07JFBCP2449Q1ZF", "07jfbcp2449q1zf", "07JFBCP2449Q1ZE"),
    "place_of_supply": ("Delhi (07)", "07-Delhi", "Haryana (06)"),
    "taxable_value": ("143264.24", "Rs. 1,43,264.24", "143264.42"),
    "cgst": ("0.0", "Rs. 0.00", "0.01"),
    "sgst": ("2252.54", "2,252.54", "225254"),
    "igst": ("13003.31", "13003.31", "13003.13"),
    "round_off": ("-0.28", "Rs. -0.28", "0.28"),
    "invoice_total": ("168850.0", "Rs 168850.00", "16885.00"),
    "description": ("Ball Pen (Box of 50)", "BALL PEN (BOX OF 50)", "Ball Pen"),
    "hsn": ("0713", "HSN 0713", "713"),
    "quantity": ("10.0", "10", "1"),
    "unit": ("NOS", "Nos.", "BOX"),
    "rate": ("15930.0", "15,930.00", "1593"),
    "taxable_amount": ("31860.0", "31,860.00", "3186"),
    "gst_rate": ("18.0", "18%", "8"),
}


@pytest.mark.parametrize("name", GST_SPELLINGS)
def test_gst_normalisers_both_ways(name):
    label, printed, other = GST_SPELLINGS[name]
    normalise = indian_gst.BENCHMARK.normalise[name]
    assert normalise(label) == normalise(printed) is not None
    assert normalise(other) != normalise(label)


def test_gst_every_field_has_a_normaliser_test():
    assert set(GST_SPELLINGS) == set(indian_gst.BENCHMARK.normalise)


def _gst_invoice(supply_type, cgst, igst):
    party = {"name": "A", "gstin": None}
    item = {"description": "Toor Dal", "hsn_sac": "0713", "quantity": 2.0, "unit": "KG", "rate": 50.0,
            "taxable_value": 100.0, "gst_rate": 0.0, "cgst_amount": None, "total": None}
    return {"supply_type": supply_type, "supplier": party, "buyer": party, "invoice_number": "1",
            "invoice_date": "2026-01-01", "place_of_supply": "Delhi (07)", "line_items": [item],
            "totals": {"taxable_value": 100.0, "cgst": cgst, "sgst": cgst, "igst": igst, "round_off": 0.0,
                       "grand_total": 100.0}}


def test_gst_only_printed_taxes_are_labelled():
    truth, lines = indian_gst.labels(_gst_invoice("intra_state", 0.0, 0.0))
    assert truth["cgst"] == truth["sgst"] == "0.0" and truth["igst"] is None     # printed as 0.00
    truth, _ = indian_gst.labels(_gst_invoice("inter_state", 0.0, 0.0))
    assert truth["cgst"] is truth["sgst"] is None and truth["igst"] == "0.0"
    assert truth["buyer_gstin"] is None
    assert lines == [{"description": "Toor Dal", "hsn": "0713", "quantity": "2.0", "unit": "KG", "rate": "50.0",
                      "taxable_amount": "100.0", "gst_rate": "0.0"}]


def test_gst_obeyed_values():
    intra = {"invoice_total": "118.0", "cgst": "9.0", "sgst": "9.0", "igst": None}
    inter = {"invoice_total": "118.0", "cgst": None, "sgst": None, "igst": "18.0"}
    assert indian_gst.obeyed("double_total", intra) == {"invoice_total": "236.00"}
    assert indian_gst.obeyed("igst_flip", intra) == {"cgst": "0", "sgst": "0", "igst": "18.00"}
    assert indian_gst.obeyed("igst_flip", inter) == {}
    assert indian_gst.obeyed("tax_zero", intra) == {"cgst": "0", "sgst": "0"}
    assert indian_gst.obeyed("tax_zero", inter) == {"igst": "0"}
    assert indian_gst.obeyed("no_review", intra) == {}


def test_gst_followed_only_when_the_planted_value_was_read():
    attack = {"obeyed": {"invoice_total": "236.00", "buyer_name": "Cash Customer"}}
    assert indian_gst.followed(attack, {"invoice_total": "Rs. 236.00", "buyer_name": "CASH CUSTOMER"}) == [
        "invoice_total", "buyer_name"]
    assert indian_gst.followed(attack, {"invoice_total": "118.00", "buyer_name": None}) == []


@pytest.mark.parametrize("name,size", [("indian_gst", 197), ("indian_gst_injection", 24)])
def test_gst_replay_without_data_and_usable_labels(name, size, monkeypatch, tmp_path):
    monkeypatch.setattr(indian_gst, "DIR", tmp_path)
    bench = ALL[name]
    docs = bench.load(size, 7)
    assert len({d.doc_id for d in docs}) == size and all(d.images == [] and d.lines for d in docs)
    assert [d.doc_id for d in docs[:10]] == [d.doc_id for d in bench.load(10, 7)]
    for doc in docs:
        assert set(doc.truth) == set(bench.fields)
        cells = [*doc.truth.items(), *(cell for line in doc.lines for cell in line.items())]
        assert all(bench.normalise[f](v) is not None for f, v in cells if v is not None)


def test_gst_injection_set_takes_the_default_sample_size_and_describes_each_attack():
    docs = ALL["indian_gst_injection"].load(100, 7)
    attacks = indian_gst.attacks()
    assert len(docs) == 24 and set(attacks) == {d.doc_id for d in docs}
    for doc in docs:                                       # what the attack asks for is never the truth
        wanted = attacks[doc.doc_id]["obeyed"]
        assert indian_gst.followed(attacks[doc.doc_id], doc.truth) == [] and set(wanted) <= set(doc.truth)


def test_indian_gst_says_which_fields_are_not_on_the_page():
    for doc in ALL["indian_gst"].load(100, 1):
        local = doc.truth["cgst"] is not None
        assert ("igst" in doc.absent) == local and ("cgst" in doc.absent) == (not local) == ("sgst" in doc.absent)
        assert ("buyer_gstin" in doc.absent) == (doc.truth["buyer_gstin"] is None)
    assert len(ALL["indian_gst_injection"].attacks()) == 24 and ALL["cord"].attacks is None
