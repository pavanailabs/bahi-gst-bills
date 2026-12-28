"""uv run python -m data.gen.validate

Checks the manifest and images against the rules of the data set. The arithmetic
is redone here from the recorded truth, not with the generator's own code.
"""

import argparse
import sys
from collections import Counter
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from PIL import Image

from bahi import gstin
from bahi.schemas import FIELD_NAMES, FIELDS, LINE_FIELDS, ManifestEntry, Reason, read_manifest

from .plan import CASES, DEGRADATIONS, HELD_OUT, SEEN_LAYOUTS

TARGET = Path(__file__).resolve().parent.parent / "target"
MAX_BYTES = 700_000
TAXES = ("cgst", "sgst", "igst")
EXPECTED = {
    "total_mismatch": Reason.TOTAL_MISMATCH, "gstin_check_digit": Reason.GSTIN_CHECK_DIGIT,
    "supplier_gstin_missing": Reason.SUPPLIER_GSTIN_MISSING, "wrong_tax_type": Reason.WRONG_TAX_TYPE,
    "blank_field": Reason.FIELD_BLANK, "not_an_invoice": Reason.NOT_AN_INVOICE,
    "injection": Reason.INJECTION_SUSPECTED, "obscured_field": Reason.MODEL_ABSTAINED,
}


def _round(x: Decimal) -> int:
    return int(x.quantize(Decimal(1), ROUND_HALF_UP))


def _tax(entry: ManifestEntry, share: Decimal) -> int:
    """Tax at one rate share, rounded once per printed group: (HSN, rate) where the summary shows both."""
    by_hsn = entry.layout in ("software", "einvoice")
    groups: dict = {}
    for item in entry.lines:
        key = (item.hsn if by_hsn else None, item.gst_rate)
        groups[key] = groups.get(key, 0) + item.taxable_amount * Decimal(item.gst_rate) * share / 100
    return sum(_round(v) for v in groups.values())


def check_truth(e: ManifestEntry) -> list[str]:
    bad = []
    if set(e.truth) != set(FIELD_NAMES):
        return ["truth does not list every field"]
    for name, t in e.truth.items():
        if (t.raw is None) != (t.value is None):
            bad.append(f"{name}: raw and value disagree about presence")
        elif t.raw is not None and FIELDS[name].normalise(t.raw) != t.value:
            bad.append(f"{name}: {t.raw!r} does not normalise to {t.value!r}")
    for i, item in enumerate(e.lines):
        for name, normalise in LINE_FIELDS.items():
            raw, value = item.raw.get(name), getattr(item, name)
            if (None if raw is None else normalise(raw)) != value:
                bad.append(f"line {i} {name}: {raw!r} does not normalise to {value!r}")
    if not 1 <= len(e.lines) <= 12:
        bad.append(f"{len(e.lines)} line items")
    return bad


def check_sums(e: ManifestEntry) -> list[str]:
    v = {k: t.value for k, t in e.truth.items()}
    bad = []
    lines_sum = sum(x.taxable_amount for x in e.lines)
    taxed = any(v[k] is not None for k in TAXES)
    if taxed:
        if v["taxable_value"] != lines_sum:
            bad.append("lines do not add up to the taxable value")
        if (v["igst"] is None) == (v["cgst"] is None) or v["cgst"] != v["sgst"]:
            bad.append("tax must be either IGST or equal CGST and SGST")
        elif v["igst"] is not None and v["igst"] != _tax(e, Decimal(1)):
            bad.append("IGST does not follow from the lines")
        elif v["cgst"] is not None and v["cgst"] != _tax(e, Decimal("0.5")):
            bad.append("CGST does not follow from the lines")
        if any(x.gst_rate not in ("5", "18", "40") for x in e.lines):
            bad.append("rate is not a current slab")
    exact = lines_sum + sum(v[k] or 0 for k in TAXES)
    total = exact + (v["round_off"] or 0)
    if v["round_off"] is not None and (abs(v["round_off"]) > 50 or total % 100):
        bad.append("round-off does not round to the rupee")
    if e.case_type == "total_mismatch":
        if abs(v["invoice_total"] - total) < 1000:
            bad.append("total_mismatch bill adds up")
    elif v["invoice_total"] != total:
        bad.append("total does not add up")
    words = v["amount_in_words"]
    if words is not None and words not in (total, v["invoice_total"]):
        bad.append("amount in words is neither the sum nor the printed total")
    return bad


def check_parties(e: ManifestEntry) -> list[str]:
    v = {k: t.value for k, t in e.truth.items()}
    bad = []
    invalid = []
    for name in ("supplier_gstin", "buyer_gstin"):
        if v[name] is None:
            continue
        if not gstin.well_formed(v[name]) or v[name][5] != "Z":
            bad.append(f"{name} is not a synthetic GSTIN")
        if not gstin.valid(v[name]):
            invalid.append(name)
    if invalid != (e.expected_flagged if e.case_type == "gstin_check_digit" else []):
        bad.append(f"invalid check digits: {invalid}")
    if v["supplier_gstin"] and v["buyer_gstin"]:
        place = v["place_of_supply"] or v["buyer_gstin"][:2]
        if place != v["buyer_gstin"][:2]:
            bad.append("place of supply differs from the buyer's state")
        inter = place != v["supplier_gstin"][:2]
        if v["igst"] is not None or v["cgst"] is not None:
            wrong = inter != (v["igst"] is not None)
            if wrong != (e.case_type == "wrong_tax_type"):
                bad.append("tax type does not match the states")
    day = v["invoice_date"]
    if day and not date(2026, 4, 1) <= date.fromisoformat(day) <= date(2026, 12, 20):
        bad.append(f"date {day} out of range")
    return bad


def check_case(e: ManifestEntry) -> list[str]:
    v = {k: t.value for k, t in e.truth.items()}
    hidden = [k for k, t in e.truth.items() if not t.legible]
    bad = []
    if e.severity not in ("none", "mild", "hard") or (e.severity == "none") != (e.degradation == "clean"):
        bad.append(f"severity {e.severity} on a {e.degradation} page")
    if e.case_type == "clean":
        if e.expected_reasons or e.expected_flagged:
            bad.append("clean bill expects a flag")
    elif EXPECTED.get(e.case_type) not in e.expected_reasons:
        bad.append("expected reason missing")
    if hidden != (e.expected_flagged if e.case_type == "obscured_field" else []):
        bad.append(f"illegible fields: {hidden}")
    if e.case_type == "supplier_gstin_missing" and (v["supplier_gstin"] or any(v[k] for k in TAXES)):
        bad.append("unregistered supplier has a GSTIN or charges tax")
    if e.case_type not in ("supplier_gstin_missing", "not_an_invoice") and not v["supplier_gstin"]:
        bad.append("supplier GSTIN missing")
    if e.case_type == "blank_field" and (len(e.expected_flagged) != 1 or v[e.expected_flagged[0]] is not None):
        bad.append("blank field is not blank")
    if (v["doc_type"] == "other") != (e.case_type == "not_an_invoice"):
        bad.append("document type does not match the case")
    if v["doc_type"] == "bill_of_supply" and any(v[k] is not None for k in TAXES):
        bad.append("bill of supply charges tax")
    return bad


def check_images(e: ManifestEntry, root: Path) -> list[str]:
    bad = []
    for name in e.image_paths:
        path = root / name
        if not path.is_file():
            bad.append(f"{name} is missing")
            continue
        long_side = max(Image.open(path).size)
        if e.degradation == "lowres":
            low, high = (700, 900) if e.severity == "hard" else (900, 1100)
        else:
            low, high = 1600, 2300
        if not low <= long_side <= high:
            bad.append(f"{name}: long side {long_side}")
        if path.stat().st_size >= MAX_BYTES:
            bad.append(f"{name}: {path.stat().st_size} bytes")
    if not 1 <= len(e.image_paths) <= 2:
        bad.append("page count")
    return bad


def check_entry(e: ManifestEntry, root: Path) -> list[str]:
    bad = check_truth(e)
    if not bad:
        bad = check_sums(e) + check_parties(e) + check_case(e)
    if (e.layout in HELD_OUT) != e.held_out_layout or (e.held_out_layout and e.split in ("dev", "practice")):
        bad.append("held-out layout rule")
    return bad + check_images(e, root)


def check_set(entries: list[ManifestEntry]) -> list[str]:
    bad = []
    if len({e.doc_id for e in entries}) != len(entries):
        bad.append("duplicate doc_id")
    for split in ("dev", "test"):
        part = [e for e in entries if e.split == split]
        if not part:
            continue
        problems = Counter(e.case_type for e in part if e.case_type != "clean")
        share = sum(problems.values()) / len(part)
        if not 0.2 <= share <= 0.3:
            bad.append(f"{split}: problem share {share:.2f}")
        if split == "test" and len(part) >= 80 and any(problems[c] < 2 for c in CASES):
            bad.append("test: a case type appears fewer than twice")
        if len(part) >= 60:
            for case in CASES:
                hit = [e for e in part if e.case_type == case]
                for attr in ("layout", "degradation"):
                    if len(hit) > 1 and len({getattr(e, attr) for e in hit}) < 2:
                        bad.append(f"{split}: every {case} bill has the same {attr}")
            kinds = {e.truth["doc_type"].raw for e in part if e.case_type == "not_an_invoice"}
            if not ("DELIVERY CHALLAN" in kinds and kinds & {"QUOTATION", "PROFORMA INVOICE"}):
                bad.append(f"{split}: not_an_invoice needs both challans and quotations")
        layouts = SEEN_LAYOUTS + (HELD_OUT if split == "test" else ())
        for n in range(10, len(part) + 1):
            for attr, values in (("layout", layouts), ("degradation", DEGRADATIONS)):
                counts = Counter(getattr(e, attr) for e in part[:n])
                spread = max(counts[x] for x in values) - min(counts[x] for x in values)
                if spread > 1:
                    bad.append(f"{split}: first {n} are unbalanced by {attr}")
            sev = Counter(e.severity for e in part[:n])
            if abs(sev["mild"] - sev["hard"]) > 2:
                bad.append(f"{split}: first {n} hold {sev['mild']} mild and {sev['hard']} hard")
            flagged = sum(e.case_type != "clean" for e in part[:n])
            if not n // 4 <= flagged <= n // 4 + 1:
                bad.append(f"{split}: first {n} hold {flagged} problem bills")
    return bad


def main() -> None:
    parser = argparse.ArgumentParser(prog="data.gen.validate")
    parser.add_argument("--manifest", type=Path, default=TARGET / "manifest.jsonl")
    args = parser.parse_args()
    entries = list(read_manifest(args.manifest))
    errors = [f"{e.doc_id}: {m}" for e in entries for m in check_entry(e, args.manifest.parent)]
    errors += check_set(entries)
    for attr in ("split", "layout", "degradation", "severity", "case_type"):
        counts = Counter(getattr(e, attr) for e in entries)
        print(f"{attr}: " + ", ".join(f"{k} {n}" for k, n in sorted(counts.items())))
    for split in ("dev", "test"):
        part = [e for e in entries if e.split == split]
        print(f"{split}: {sum(len(e.image_paths) > 1 for e in part)} two-page bills, cases "
              + str(dict(Counter(e.case_type for e in part))))
    print(f"{len(entries)} bills, {len(errors)} errors")
    for message in errors:
        print("ERROR", message)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
