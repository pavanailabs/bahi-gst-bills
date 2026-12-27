"""FATURA (synthetic invoices, 50 templates, CC BY 4.0): header fields."""

from __future__ import annotations

import csv
import io
import json
import re
import zipfile

from bahi import normalise as N

from .base import BenchDoc, Benchmark
from .common import DATA, fetch, sample, write_labels

URL = "https://zenodo.org/api/records/10371464/files/FATURA2.zip/content"
SHA256 = "984e3812b8b7c632e668a2dd92afab5ae44631face24efe53e543910e5fca474"
PATH = DATA / "fatura" / "FATURA2.zip"
ROOT = "invoices_dataset_final"
SPLIT = f"{ROOT}/strat1_test.csv"     # the authors' test split that mixes all templates
ATTRIBUTION = ("Labels derived from the FATURA dataset (Limam, Dhiaf, Kessentini), "
               "https://zenodo.org/records/10371464, CC BY 4.0. Changes: strat1 test split only, "
               "selected labels renamed to our field names; see benchmarks/README.md.")


def amount(text) -> int | None:
    """'TOTAL : 694.09 USD' -> 69409. The labels keep the caption and currency, so both sides
    lose a leading caption ending in ':' and a currency mark; the number itself is read as usual."""
    if text is None:
        return None
    s = re.sub(r"(?i)^\s*(sub[_ ]?total|total|balance[_ ]due|due[_ ]amount|amount[_ ]due)\s*:?", "", str(text))
    return N.amount_paise(re.sub(r"(?i)\b(usd|eur|gbp|inr)\b|[$€£]", "", s).strip())


def invoice_number(text) -> str | None:
    """Drops the printed caption ('INVOICE ID', 'INVOICE #', 'Invoice number'), not an 'INV' prefix."""
    if text is None:
        return None
    return N.invoice_number(re.sub(r"(?i)^\s*(tax\s+)?invoice\s*(id\b|number\b|no\b\.?|#)\s*:?", "", str(text)))


def party(text) -> str | None:
    """The labelled buyer block is caption, name, address, contacts: the name is its first line."""
    if text is None:
        return None
    s = re.sub(r"(?i)^\s*(bill(ed)?[_ ]to|buyer)\s*:?\s*", "", str(text))
    return N.name(s.strip().split("\n")[0])


def gstin(text) -> str | None:
    """'(GSTIN: ...' and 'GSTIN/UIN ...' captions are not part of the number."""
    if text is None:
        return None
    s = re.sub(r"(?i)^\W*gst\s*in(\s*/\s*uin|\s+code|\s+no\b\.?)?\W*", "", str(text))
    return N.gstin(s)


NUMBER_WORDS = frozenset(
    "and one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand".split())


def _unwrap(match: re.Match) -> str:
    """'and-<newline>forty' is two words, 'thirty-<newline>-nine' too, 'ninet-<newline>y' is one."""
    head, hyphen, tail = match.groups()
    two_words = hyphen or (head in NUMBER_WORDS and tail in NUMBER_WORDS)
    return f"{head} {tail}" if two_words else head + tail


def words(text) -> int | None:
    """These invoices wrap the amount with a hyphen, inside or between words, and print paise as
    digit words after 'point' ('point three' is 30 paise)."""
    if text is None:
        return None
    s = re.sub(r"([a-z]*)-\s+(-?)([a-z]*)", _unwrap, str(text).casefold())
    s = re.sub(r"^\s*total in words\s*:?", "", s)
    whole, _, fraction = s.partition(" point ")
    paise = N.words_paise(whole)
    if paise is None or not fraction:
        return paise
    digits = "zero one two three four five six seven eight nine".split()
    spoken = fraction.split()
    if len(spoken) > 2 or any(w not in digits for w in spoken):
        return None
    return paise + int("".join(str(digits.index(w)) for w in spoken).ljust(2, "0"))


def labels(annotation: dict) -> dict:
    def text(*keys: str) -> str | None:
        """None unless exactly one of the keys is labelled."""
        found = [annotation[k]["text"] for k in keys if isinstance(annotation.get(k), dict) and annotation[k].get("text")]
        return found[0] if len(found) == 1 else None

    return {
        "supplier_name": text("SELLER_NAME"),
        "buyer_name": text("BUYER", "BILL_TO"),       # None when a page names two different buyers
        "supplier_gstin": text("GSTIN_SELLER"),       # the bare 'GSTIN' label does not say whose it is
        "buyer_gstin": text("GSTIN_BUYER"),
        "invoice_number": text("NUMBER"),
        "invoice_date": text("DATE"),
        # With a discount line the subtotal is before discount, so it is not the taxable value.
        "taxable_value": None if "DISCOUNT" in annotation else text("SUB_TOTAL"),
        "invoice_total": text("TOTAL"),
        "amount_in_words": text("TOTAL_WORDS"),
    }


def download() -> None:
    fetch(URL, PATH, SHA256)
    out = []
    with zipfile.ZipFile(PATH) as archive:
        for row in csv.DictReader(io.StringIO(archive.read(SPLIT).decode("utf-8"))):
            annotation = json.loads(archive.read(f"{ROOT}/Annotations/Original_Format/{row['annot_path']}"))
            out.append({"doc_id": "fatura-" + row["img_path"].removesuffix(".jpg"), "truth": labels(annotation)})
    write_labels("fatura", ATTRIBUTION, out)


def load(n: int, seed: int) -> list[BenchDoc]:
    docs = sample("fatura", n, seed)
    if PATH.exists():
        with zipfile.ZipFile(PATH) as archive:
            for doc in docs:
                doc.images = [archive.read(f"{ROOT}/images/{doc.doc_id.removeprefix('fatura-')}.jpg")]
    return docs


BENCHMARK = Benchmark(
    name="fatura",
    licence="CC BY 4.0",
    source="https://zenodo.org/records/10371464",
    # N.iso_date: the pages print '10-Sep-2016', and a model may answer '10/09/2016' or ISO; day first either way.
    # N.name: exact match apart from case, punctuation, spacing and '&' for 'and'; no fuzzy matching.
    fields=("supplier_name", "supplier_gstin", "invoice_number", "invoice_date", "buyer_name", "buyer_gstin",
            "taxable_value", "invoice_total", "amount_in_words"),
    has_lines=False,
    normalise={"supplier_name": N.name, "supplier_gstin": gstin, "invoice_number": invoice_number,
               "invoice_date": N.iso_date, "buyer_name": party, "buyer_gstin": gstin,
               "taxable_value": amount, "invoice_total": amount, "amount_in_words": words},
    load=load,
    note="Apply normalise to the prediction's raw text, not its value. Synthetic, templated, not Indian "
         "GST; replaces SROIE, whose licence we could not confirm from the organisers. Use it for reading "
         "accuracy only: its printed amounts mostly do not add up, so checks should flag many pages.",
)
