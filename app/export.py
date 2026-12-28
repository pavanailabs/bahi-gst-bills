"""The purchase register: one CSV row per bill, and one per line item."""

from __future__ import annotations

import csv
import re
from pathlib import Path

from .review import Effective, effective, plain, sentence
from .store import Batch

BILL_COLUMNS = {
    "supplier_name": "Supplier name", "supplier_gstin": "Supplier GSTIN", "invoice_number": "Invoice number",
    "invoice_date": "Invoice date", "place_of_supply": "Place of supply", "taxable_value": "Taxable value",
    "cgst": "CGST", "sgst": "SGST", "igst": "IGST", "round_off": "Round-off", "invoice_total": "Total",
}
BILL_HEADER = [*BILL_COLUMNS.values(), "Status", "Decided by", "Note", "File"]
LINE_HEADER = ["Supplier GSTIN", "Invoice number", "Description", "HSN/SAC", "Quantity", "Unit", "Rate",
               "Taxable amount", "GST rate", "Status", "File"]
_NUMBER = re.compile(r"-?\d+(\.\d+)?")


def safe_cell(text: str) -> str:
    """Stop a spreadsheet running text from a bill as a formula. Numbers, including
    negative ones, stay numbers."""
    if _NUMBER.fullmatch(text):
        return text
    if text.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")) or text.startswith(("\t", "\r")):
        return "'" + text
    return text


def effective_bills(batch: Batch) -> dict[str, tuple]:
    """bill id -> (BillResult, Effective) for every bill that has been read."""
    decisions = batch.decisions()
    return {i: (r, effective(r, decisions.get(i, {}))) for i, r in batch.results().items()}


def duplicates(batch: Batch, bills: dict[str, tuple]) -> dict[str, list[str]]:
    """bill id -> the files of other bills with the same supplier GSTIN and invoice number."""
    seen: dict[tuple, list[str]] = {}
    for bill_id, (_, eff) in sorted(bills.items()):
        key = (eff.values.get("supplier_gstin"), eff.values.get("invoice_number"))
        if all(key) and not eff.left_out:
            seen.setdefault(key, []).append(bill_id)
    names = {b["id"]: b["filename"] for b in batch.bills}
    return {i: [names[j] for j in group if j != i] for group in seen.values() if len(group) > 1 for i in group}


def _cell(eff: Effective, name: str) -> str:
    value = eff.values.get(name)
    if name in ("supplier_name", "supplier_gstin", "invoice_number"):
        return eff.texts.get(name, "")
    if value is None:
        return ""
    if name == "invoice_date":
        return value
    if name == "place_of_supply":
        return eff.texts[name]
    return plain(value)


def _line_row(eff: Effective, item, filename: str) -> list[str]:
    return [
        eff.texts.get("supplier_gstin", ""), eff.texts.get("invoice_number", ""),
        item.raw.get("description") or item.description or "", item.hsn or "", item.quantity or "",
        item.unit or "", item.rate or "",
        "" if item.taxable_amount is None else plain(item.taxable_amount), item.gst_rate or "",
        eff.status, filename,
    ]


def _notes(eff: Effective, twins: list[str]) -> list[str]:
    """What someone who sees only the register needs to know about this row."""
    notes = [f"Possible duplicate of {', '.join(twins)}."] if twins else []
    if eff.values.get("doc_type") == "bill_of_supply" and not any(eff.values.get(t) for t in ("cgst", "sgst", "igst")):
        notes.append("Bill of supply: no tax is charged on it.")
    if eff.status == "not reviewed":
        notes += [sentence(reason, None, eff.values, {}) for reason in eff.open_problems]
        notes.append(f"{eff.outstanding} to check.")
    return notes


def tables(batch: Batch) -> tuple[list[list[str]], list[list[str]], dict]:
    """Register rows, line-item rows, and counts for the screen. Bills that are
    left out appear in neither table; unfinished ones are marked as such."""
    bills = effective_bills(batch)
    twins = duplicates(batch, bills)
    register, lines = [], []
    summary = {"accepted": 0, "reviewed": 0, "not_reviewed": [], "not_read": [], "left_out": [], "duplicates": []}
    for bill in batch.bills:
        filename = bill["filename"]
        if bill["id"] not in bills:
            summary["not_read"].append(filename)
            register.append([""] * len(BILL_COLUMNS) + ["not read yet", "", "", filename])
            continue
        result, eff = bills[bill["id"]]
        if eff.left_out:
            summary["left_out"].append(filename)
            continue
        if eff.status == "not reviewed":
            summary["not_reviewed"].append(filename)
        else:
            summary[eff.status] += 1
        if bill["id"] in twins:
            summary["duplicates"].append(filename)
        decided = ", ".join(eff.reviewers) or ("automatic" if eff.status == "accepted" else "")
        register.append([_cell(eff, n) for n in BILL_COLUMNS] + [eff.status, decided, " ".join(_notes(eff, twins.get(bill["id"], []))), filename])
        lines += [_line_row(eff, item, filename) for item in eff.lines]
    return register, lines, summary


def _write(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:    # the BOM makes Excel read Hindi
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows([safe_cell(c) for c in row] for row in rows)


def write(batch: Batch) -> tuple[dict[str, Path], dict]:
    """Write both CSV files into the batch folder. Unfinished batches get DRAFT in the name."""
    register, lines, summary = tables(batch)
    draft = "-DRAFT" if summary["not_reviewed"] or summary["not_read"] else ""
    folder = batch.folder / "export"
    folder.mkdir(exist_ok=True)
    for old in folder.glob("*.csv"):
        old.unlink()
    paths = {"register": folder / f"purchase-register{draft}.csv", "lines": folder / f"line-items{draft}.csv"}
    _write(paths["register"], BILL_HEADER, register)
    _write(paths["lines"], LINE_HEADER, lines)
    return paths, summary
