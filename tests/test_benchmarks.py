import pytest

from benchmarks import ALL, cord, fatura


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
