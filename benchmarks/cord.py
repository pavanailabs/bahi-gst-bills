"""CORD v2 (Indonesian receipts, CC BY 4.0): totals and line items."""

from __future__ import annotations

import json
import re

from bahi import normalise as N

from .base import BenchDoc, Benchmark
from .common import DATA, fetch, sample, write_labels

REVISION = "7f0115a4b758a71d6473b8d085751692da2fef98"
FILE = "test-00000-of-00001-9c204eb3f4e11791.parquet"
URL = f"https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/{REVISION}/data/{FILE}"
SHA256 = "51c65f1788faff392abe2a0b55b023eb23e9be551c509138eaa3a832514224e7"
PATH = DATA / "cord" / FILE
ATTRIBUTION = ("Labels derived from CORD v2 (Park et al., 2019), NAVER CLOVA, "
               "https://github.com/clovaai/cord, CC BY 4.0. Changes: test split only, "
               "selected labels renamed to our field names; see benchmarks/README.md.")

LINE_MAP = {"nm": "description", "cnt": "quantity", "unitprice": "rate", "price": "taxable_amount"}
# Anything here between subtotal and total means the subtotal may not be the taxable value.
EXTRA_CHARGES = ("discount_price", "service_price", "othersvc_price", "etc")


def amount(text) -> int | None:
    """Rupiah: '50.000', '50,000' and 'Rp 50.000,00' are all fifty thousand (returned in paise).

    '@' (unit price) and '*' are printed marks, not part of the number.

    A separator followed by exactly three digits groups thousands; a last group of one or two
    digits is the decimal part. Anything else is unreadable rather than guessed. The shared
    Indian normaliser would read '50.000' as fifty, so it cannot be used here."""
    if text is None:
        return None
    s = re.sub(r"(?i)\brp\.?|idr|[@*]|\s|,-$", "", str(text))
    negative = s.startswith("-") or (s.startswith("(") and s.endswith(")"))
    s = s.strip("-()")
    grouped = re.fullmatch(r"(\d{1,3}(?:([.,])\d{3})(?:\2\d{3})*)(?:(?!\2)[.,](\d{1,2}))?", s)
    plain = re.fullmatch(r"(\d+)(?:[.,](\d{1,2}))?", s)
    if grouped:
        whole, fraction = re.sub(r"[.,]", "", grouped[1]), grouped[3]
    elif plain:
        whole, fraction = plain[1], plain[2]
    else:
        return None
    paise = int(whole) * 100 + int((fraction or "").ljust(2, "0"))
    return -paise if negative else paise


def quantity(text) -> str | None:
    """Receipts print counts as '1', '1X', '1 x' or 'x1'; the x is a times sign, not part of the number."""
    if text is None:
        return None
    return N.decimal_str(re.sub(r"(?i)^\s*x\s*|\s*x\s*$", "", str(text)))


def _as_list(node) -> list:
    return node if isinstance(node, list) else [node] if node else []


def _leaf(node: dict, key: str) -> str | None:
    """A label repeated on the receipt comes as a list; use it only if every copy agrees."""
    value = node.get(key)
    if isinstance(value, list):
        value = value[0] if len({str(v) for v in value}) == 1 else None
    return value if isinstance(value, str) else None


def _taxable(subtotal: dict, total: str | None) -> str | None:
    """The receipt's subtotal counts as taxable value only when the labels show subtotal + tax = total.
    Many receipts print tax-inclusive subtotals, where the two mean different things."""
    if any(key in subtotal for key in EXTRA_CHARGES):
        return None
    base, tax = _leaf(subtotal, "subtotal_price"), _leaf(subtotal, "tax_price")
    values = [amount(base), amount(tax), amount(total)]
    if None in values or values[0] + values[1] != values[2]:
        return None
    return base


def labels(gt_parse: dict) -> tuple[dict, list[dict]]:
    total_node = (_as_list(gt_parse.get("total")) or [{}])[0]
    subtotal_node = (_as_list(gt_parse.get("sub_total")) or [{}])[0]
    total = _leaf(total_node, "total_price")
    truth = {"invoice_total": total, "taxable_value": _taxable(subtotal_node, total)}
    lines = []
    for item in _as_list(gt_parse.get("menu")):
        for row in [item, *_as_list(item.get("sub"))]:     # sub-items are printed rows too
            line = {ours: _leaf(row, theirs) for theirs, ours in LINE_MAP.items()}
            line = {k: v for k, v in line.items() if v is not None}
            if line:
                lines.append(line)
    return truth, lines


def _rows() -> list[dict]:
    import pyarrow.parquet as pq

    return pq.read_table(PATH).to_pylist()


def download() -> None:
    fetch(URL, PATH, SHA256)
    out = []
    for i, row in enumerate(_rows()):
        truth, lines = labels(json.loads(row["ground_truth"])["gt_parse"])
        out.append({"doc_id": f"cord-test-{i:03d}", "truth": truth, "lines": lines})
    write_labels("cord", ATTRIBUTION, out)


def load(n: int, seed: int) -> list[BenchDoc]:
    docs = sample("cord", n, seed)
    if PATH.exists():
        rows = _rows()
        for doc in docs:
            doc.images = [rows[int(doc.doc_id.rsplit("-", 1)[1])]["image"]["bytes"]]
    return docs


BENCHMARK = Benchmark(
    name="cord",
    licence="CC BY 4.0",
    source="https://github.com/clovaai/cord",
    fields=("invoice_total", "taxable_value"),
    has_lines=True,
    normalise={"invoice_total": amount, "taxable_value": amount, "description": N.name,
               "quantity": quantity, "rate": amount, "taxable_amount": amount},
    load=load,
    note="Apply normalise to the prediction's raw text, not its value: the Indian normaliser reads "
         "'50.000' as 50. A line's taxable_amount is the printed line price, which may include tax.",
)
