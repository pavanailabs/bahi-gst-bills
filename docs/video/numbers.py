"""Every result figure in the video, looked up in the generated tables through docs/fill.py."""

from __future__ import annotations

import json
from pathlib import Path

from docs import fill

SYSTEMS = (("bahi", "Bahi"), ("patram_one_pass_accept_all", "Patram, one pass"),
           ("patram_one_pass_our_checks", "One pass + our checks"),
           ("tesseract_rules_accept_all", "Tesseract + rules"))
BENCHMARKS = (("indian_gst", "public Indian GST invoice set"), ("cord", "CORD receipts"),
              ("fatura", "FATURA invoices"))


def percent(text: str) -> float:
    """'93.2%' -> 93.2"""
    return float(text.strip().rstrip("%"))


def spoken(value: float) -> str:
    """A percentage for the ear: whole above ten, one decimal below, never a false zero."""
    if value == 0:
        return "zero percent"
    if value < 0.1:
        return "under a tenth of a percent"
    if value > 99.4 and value < 100:
        return "over 99 percent"
    text = f"{value:.0f}" if value >= 10 else f"{value:.1f}".removesuffix(".0")
    return f"{text} percent"


def look_up(tables: Path, results: Path) -> dict:
    """The figures, the narration built on them, and why they may not be published (if so)."""
    sources = fill.Sources(tables.resolve(), results.resolve())

    def get(spec: str) -> str:
        return fill.number(sources, spec)

    def count(spec: str) -> int:
        return int(get(f"{spec} fmt=num"))

    def cleared(key: str) -> tuple[str, str]:
        """(bills with an error, all bills) among those that nobody has to look at."""
        text = get(f"bills/{key}/untouched_bills_with_any_error_lines_included fmt=full")        # "1 of 54" or "n/a"
        return tuple(text.split(" of ")) if " of " in text else ("-", "0")

    split = get("summary#split")
    bills = int(get("summary#target/bills"))
    rows = []
    for key, label in SYSTEMS:
        rows.append({
            "label": label,
            "accepted": get(f"headline/{key}/fields_accepted"),
            "silent": get(f"headline/{key}/silent_errors"),
            "items": get(f"headline/{key}/exact_line_items"),
            "alone": cleared(key)[1],
            "alone_wrong": cleared(key)[0],
        })
    bahi, single, checked, ocr = rows
    wrong = count("headline/bahi/silent_errors")
    fields = int(get("headline/bahi/silent_errors fmt=den"))
    clean_sent = count("headline/bahi/clean_bills_sent_to_a_person")
    clean = int(get("headline/bahi/clean_bills_sent_to_a_person fmt=den"))

    benchmark = None
    for name, label in BENCHMARKS:
        if (sources.tables / f"benchmark_{name}.json").is_file():
            benchmark = {
                "label": label,
                "documents": get(f"summary#benchmarks/{name}/documents"),
                "bahi": get(f"benchmark_{name}/bahi/text_read_correctly_all_fields"),
                "single": get(f"benchmark_{name}/patram_one_pass_accept_all/text_read_correctly_all_fields"),
                "silent": get(f"benchmark_{name}_trust/bahi:printed_fields/silent_errors"),
                "silent_single": get(f"benchmark_{name}_trust/patram_one_pass_accept_all:printed_fields/silent_errors"),
            }
            break

    test = split == "test"
    what = f"{bills} test bills never used for tuning" if test else f"{bills} development bills"
    say = f"{'On' if test else 'These are draft figures, on'} {what}, Bahi accepted "
    say += f"{spoken(percent(bahi['accepted']))} of the fields, and "
    say += ("none of them were wrong. " if wrong == 0 else
            f"{spoken(percent(bahi['silent']))} of all fields were wrong without a flag. ")
    say += (f"One plain Patram pass, accepting everything: {spoken(percent(single['silent']))}. "
            f"Tesseract with rules: {spoken(percent(ocr['silent']))}. ")
    if percent(checked["silent"]) < percent(bahi["silent"]):
        say += (f"Our checks on a single pass let less through, {spoken(percent(checked['silent']))}, but they accept only "
                f"{spoken(percent(checked['accepted']))} of the fields. ")
    say += f"Bahi cleared {bahi['alone']} bills with nobody looking: {bahi['alone_wrong']} had an error."
    if benchmark:
        say += (f" On the {benchmark['label']}, Bahi read {spoken(percent(benchmark['bahi']))} of fields "
                f"correctly; one pass, {spoken(percent(benchmark['single']))}.")

    failures = json.loads(sources.read(sources.tables / "failures.json"))
    names = any(f["field"] in ("supplier_name", "buyer_name") for f in failures)
    accepted_wrong = wrong
    tables = get("headline/bahi/accepted_item_tables_with_an_error")        # "1 of 56"
    planted = int(get("headline/bahi/planted_problems_caught fmt=den"))
    missed = planted - count("headline/bahi/planted_problems_caught")
    tables_wrong = int(tables.split()[0])

    fail = f"What still goes wrong? {clean_sent} of {clean} bills with nothing wrong still went to a person. "
    if names:
        fail += "Names are sometimes misread. "
    second_page = ""
    try:
        second_page = get("breakdowns/pages:more_than_one_page/bahi_silent_errors")       # "12 of 90"
    except fill.FillError:
        pass
    late = int(second_page.split()[0]) if second_page else 0
    if accepted_wrong:
        fail += f"{accepted_wrong} wrong values slipped through"
        fail += (f", {late} of them on two-page bills, where Bahi missed the totals on page two. "
                 if late * 2 > accepted_wrong else ". ")
    fail += "Accepted does not mean certain."

    same_coverage = ""
    if (sources.tables / "equal_coverage.json").is_file():
        ours = get("equal_coverage/bahi/of_which_wrong")
        theirs = get("equal_coverage/patram_one_pass_accept_all/of_which_wrong")
        same_coverage = (f"Held to the same number of accepted fields as Bahi: wrong among them, "
                         f"Bahi {ours}; one Patram pass {theirs}.")

    refused = fill.not_publishable(sources)
    return {
        "draft": refused or ([] if test else [f"the tables are for the {split} split"]),
        "split": split, "bills": bills, "what": what, "rows": rows, "wrong": wrong, "fields": fields,
        "clean_sent": clean_sent, "clean": clean, "names": names, "accepted_wrong": accepted_wrong,
        "late": late, "benchmark": benchmark, "same_coverage": same_coverage,
        "tables": tables, "tables_wrong": tables_wrong, "planted": planted, "missed": missed,
        "results_say": say,
        "results_caption": f"Measured on {what}",
        "failures_say": fail,
        "failures_caption": "What still goes wrong",
    }
