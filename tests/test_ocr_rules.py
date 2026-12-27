"""The OCR baseline's rules, on stored TSV. Tesseract is not needed."""

import json

from baselines import tesseract_ocr as T
from baselines.header_rules import amounts_in, fix_gstin
from baselines.ocr_rules import extract_ocr, from_words
from bahi.client import raw_path
from bahi.pipeline import accept_everything
from bahi.schemas import FIELD_NAMES, State

CHAR, HEIGHT = 14, 24


def tsv(*lines):
    """Slim TSV as stored: each line is (y, (x, "text of one cell"), ...)."""
    rows = ["\t".join(T.COLUMNS)]
    for y, *cells in lines:
        for x, text in cells:
            for word in text.split():
                rows.append(f"{x}\t{y}\t{CHAR * len(word)}\t{HEIGHT}\t95.0\t{word}")
                x += CHAR * (len(word) + 1)
    return "\n".join(rows)


INVOICE = tsv(
    (40, (480, "TAX INVOICE")),
    (100, (60, "Kaveri Traders")),
    (160, (60, "12 Market Road, Mysuru 570001"), (800, "Invoice No: KT/042")),
    (195, (60, "GSTIN: 29AAAZK1234K1ZA"), (800, "Date: 05/11/2026")),
    (270, (60, "Bill To:")),
    (305, (60, "Tunga Stores")),
    (340, (60, "GSTIN: 29BBBZM5678M1ZC")),
    (375, (60, "Place of Supply: Karnataka (29)")),
    (450, (60, "S.No"), (130, "Description"), (520, "HSN"), (660, "Qty"), (760, "Rate"), (900, "Amount"), (1100, "GST %")),
    (500, (60, "1"), (130, "Steel Bolts"), (520, "7318"), (660, "10"), (760, "100.00"), (900, "1,000.00"), (1100, "18%")),
    (545, (60, "2"), (130, "Copper wire"), (520, "7408"), (660, "2"), (760, "250.00"), (900, "500.00"), (1100, "18%")),
    (700, (700, "Taxable Value"), (1000, "1,500.00")),
    (742, (700, "CGST @ 9%"), (1000, "135.00")),
    (784, (700, "SGST @ 9%"), (1000, "135.00")),
    (826, (700, "Round Off"), (1000, "0.00")),
    (868, (700, "Grand Total"), (1000, "₹ 1,770.00")),
    (940, (60, "Amount in words: Rupees One Thousand Seven Hundred and Seventy Only")),
)

RECEIPT = tsv(
    (10, (100, "KEDAI MAJU SDN BHD")),
    (50, (100, "No 3, Jalan Besar 43000 Kajang")),
    (90, (100, "Date: 14/03/2018"), (500, "Time: 12:01")),
    (150, (100, "2 Kopi O"), (600, "4.40")),
    (190, (100, "1 Roti Bakar"), (600, "3.00")),
    (240, (100, "TOTAL"), (600, "RM7.40")),
    (280, (100, "CASH"), (600, "10.00")),
    (320, (100, "CHANGE"), (600, "2.60")),
)


def values(extraction):
    return {name: readings[0].value for name, readings in extraction.readings.items()}


def test_invoice_header_and_lines():
    x = from_words(T.parse_words(INVOICE), "a", "demo", "tesseract-test")
    assert values(x) == {
        "doc_type": "tax_invoice", "supplier_name": "kaveri traders", "supplier_gstin": "29AAAZK1234K1ZA",
        "invoice_number": "KT/042", "invoice_date": "2026-11-05", "buyer_name": "tunga stores",
        "buyer_gstin": "29BBBZM5678M1ZC", "place_of_supply": "29", "taxable_value": 150000, "cgst": 13500,
        "sgst": 13500, "igst": None, "round_off": 0, "invoice_total": 177000, "amount_in_words": 177000}
    assert x.readings["igst"][0].state == State.ABSENT
    assert x.readings["cgst"][0].confidence == 0.95
    assert [(i.description, i.hsn, i.quantity, i.rate, i.taxable_amount, i.gst_rate) for i in x.lines[0].items] == [
        ("steel bolts", "7318", "10", "100", 100000, "18"), ("copper wire", "7408", "2", "250", 50000, "18")]


def test_quantity_with_unit_and_wrapped_description():
    words = T.parse_words(tsv(
        (10, (10, "Description"), (400, "Quantity"), (600, "Rate"), (800, "Amount")),
        (50, (10, "Ball Bearing"), (400, "40 Nos"), (600, "125.00"), (800, "5,000.00")),
        (80, (10, "(sealed type)")),
        (400, (10, "continued on next page"))))
    [item] = from_words(words, "w", "demo", "tesseract-test").lines[0].items
    assert (item.description, item.quantity, item.unit) == ("ball bearing sealed type", "40", "nos")


def test_doubled_z_in_a_gstin():
    x = from_words(T.parse_words(tsv((10, (10, "GSTIN: 29AAAZK1234K12ZA")))), "z", "demo", "tesseract-test")
    assert x.readings["supplier_gstin"][0].value == "29AAAZK1234K1ZA"


def test_receipt_subset_of_fields():
    fields = ("supplier_name", "invoice_date", "invoice_total")
    x = from_words(T.parse_words(RECEIPT), "r", "sroie", "tesseract-test", fields=fields)
    assert tuple(x.readings) == fields
    assert values(x) == {"supplier_name": "kedai maju sdn bhd", "invoice_date": "2018-03-14", "invoice_total": 740}
    assert [(i.description, i.quantity, i.taxable_amount) for i in x.lines[0].items] == [
        ("kopi o", "2", 440), ("roti bakar", "1", 300)]


def test_nothing_on_the_page_is_absent():
    x = from_words(T.parse_words(tsv((10, (10, "hello")))), "e", "demo", "tesseract-test", lines=False)
    assert x.lines == [] and set(x.readings) == set(FIELD_NAMES)
    assert all(r[0].state == State.ABSENT and r[0].value is None for n, r in x.readings.items() if n != "supplier_name")


def test_sparse_pass_only_fills_gaps():
    first = T.parse_words(tsv((10, (10, "Invoice No: A1"))))
    second = T.parse_words(tsv((10, (10, "Invoice No: B2")), (60, (10, "Grand Total"), (400, "50.00"))))
    x = from_words(first, "g", "demo", "tesseract-test", sparse=second)
    assert x.readings["invoice_number"][0].value == "A1" and x.readings["invoice_total"][0].value == 5000


def test_amounts_skip_percentages():
    words = T.parse_words(tsv((0, (0, "@ 9% ₹1,23,456.50"))))
    assert [a.raw for a in amounts_in(words)] == ["1,23,456.50"]


def test_gstin_confusions_fixed_by_position_only():
    assert fix_gstin("Z9AAAZKI234K1ZA") == "29AAAZK1234K1ZA"
    assert fix_gstin("29AAAZK1234K1ZQ") == "29AAAZK1234K1ZQ"   # a wrong check character stays wrong


def test_replay_reads_the_stored_ocr(tmp_path):
    record = {"doc_id": "a", "config": T.OCR_CONFIG, "images": ["0"], "seconds": 1.5,
              "pages": [{"width": 1240, "height": 1754, "angle": 0, "tsv": INVOICE, "sparse": INVOICE}]}
    path = raw_path("tesseract-9.9", "demo", tmp_path)
    T._store(path, record)
    T._store(path, record)
    assert [json.loads(line)["doc_id"] for line in path.read_text().splitlines()] == ["a"]
    x = extract_ocr([], "a", "demo", replay=True, root=tmp_path)
    assert x.model_id == "tesseract-9.9" and x.calls[0].latency_s == 1.5 and x.calls[0].cached
    result = accept_everything(x, "ocr_rules")
    assert result.fields["invoice_total"].value == 177000 and len(result.lines) == 2 and result.seconds == 1.5
