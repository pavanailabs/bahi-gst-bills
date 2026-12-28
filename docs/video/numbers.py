"""Every result figure in the video, looked up in the generated tables through docs/fill.py."""

from __future__ import annotations

import json
from pathlib import Path

from docs import fill

SYSTEMS = (("bahi", "Bahi"), ("patram_one_pass_accept_all", "Patram, one pass"),
           ("patram_one_pass_our_checks", "One pass + our checks"),
           ("tesseract_rules_accept_all", "Tesseract + rules"))
BENCHMARKS = (("indian_gst", "public Indian GST invoice set", "public synthetic GST invoices"),
              ("cord", "CORD receipts", "public receipts"), ("fatura", "FATURA invoices", "public invoices"))


BUILD = "patram1.5-7b-mlx-4bit"        # the weights of the published tables
OFFICIAL = "patram1.5-7b-bf16-vllm"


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


def spoken_count(n: int) -> str:
    small = "zero one two three four five six seven eight nine ten".split()
    return small[n] if n < len(small) else str(n)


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
    for name, label, aloud in BENCHMARKS:
        if (sources.tables / f"benchmark_{name}.json").is_file():
            benchmark = {
                "name": name, "label": label, "spoken": aloud,
                "documents": get(f"summary#benchmarks/{name}/documents"),
                "bahi": get(f"benchmark_{name}/bahi/text_read_correctly_all_fields"),
                "single": get(f"benchmark_{name}/patram_one_pass_accept_all/text_read_correctly_all_fields"),
                "silent": get(f"benchmark_{name}_trust/bahi:printed_fields/silent_errors"),
                "silent_single": get(f"benchmark_{name}_trust/patram_one_pass_accept_all:printed_fields/silent_errors"),
            }
            break

    test = split == "test"
    what = f"{bills} synthetic test bills never used for tuning" if test else f"{bills} development bills"
    for row, (key, _) in zip(rows, SYSTEMS):
        row["critical"] = get(f"headline/{key}/bills_with_every_critical_field_correct")
        row["public"] = get(f"benchmark_{benchmark['name']}_trust/{key}:printed_fields/silent_errors") if benchmark else "-"
    say = "On" if test else "These are draft figures. On"
    say += (f" {bills} synthetic {'test' if test else 'development'} bills, one plain reading got every key field right on {spoken(percent(single['critical']))}. "
            f"Bahi: {spoken(percent(bahi['critical']))}. ")
    say += (f"Silent errors {'fell' if percent(bahi['silent']) < percent(single['silent']) else 'went'} from "
            f"{spoken(percent(single['silent']))} to {spoken(percent(bahi['silent'])).removesuffix(' percent')}.")
    if benchmark:
        say += (f" On {benchmark['spoken']}, from {spoken(percent(benchmark['silent_single'])).removesuffix(' percent')} to "
                f"{spoken(percent(benchmark['silent'])).removesuffix(' percent')}.")

    official = None         # the same bills with the official weights on BharatGen's own server
    if (sources.tables / f"{OFFICIAL}-test" / "headline.json").is_file():
        official = {k: get(f"{OFFICIAL}-test/headline/{s}/silent_errors") for k, s in (("bahi", "bahi"), ("single", "patram_one_pass_accept_all"))}
        say += (f" With the full official weights, from {spoken(percent(official['single'])).removesuffix(' percent')} to "
                f"{spoken(percent(official['bahi'])).removesuffix(' percent')}.")

    failures = json.loads(sources.read(sources.tables / "failures.json"))
    names = any(f["field"] in ("supplier_name", "buyer_name") for f in failures)
    accepted_wrong = wrong
    tables = get("headline/bahi/accepted_item_tables_with_an_error")        # "1 of 56"
    planted = int(get("headline/bahi/planted_problems_caught fmt=den"))
    missed = planted - count("headline/bahi/planted_problems_caught")
    tables_wrong = int(tables.split()[0])

    second_page = ""
    try:
        second_page = get("breakdowns/pages:more_than_one_page/bahi_silent_errors")       # "12 of 90"
    except fill.FillError:
        pass
    late = int(second_page.split()[0]) if second_page else 0
    fail = f"It is not perfect. {clean_sent} of {clean} clean bills still went to a person. "
    if accepted_wrong:
        fail += (f"{late} of {accepted_wrong} silent errors were on two-page bills. " if late * 2 > accepted_wrong
                 else f"{accepted_wrong} wrong values slipped through. ")
    repair = None           # the second test: both versions on the same new two-page bills
    if (path := sources.tables / f"{BUILD}-test2" / "versions.json").is_file():
        two_pages = next(r[1] for r in json.loads(sources.read(path))["rows"] if r[0] == "more than one page")
        row = f"{BUILD}-test2/versions/more_than_one_page:{two_pages}:silent_errors/"
        repair = {"bills": two_pages, "before": count(row + "first_version"), "after": count(row + "current_version")}
    if repair and late and repair["after"] < repair["before"]:
        fail += (f"We repaired that: on {repair['bills']} new ones, they fell from {repair['before']} to "
                 f"{repair['after'] or 'zero'}. ")
    fail += "Our bills are synthetic. Real ones come next."

    same_coverage = ""
    if (sources.tables / "equal_coverage.json").is_file():
        ours = get("equal_coverage/bahi/of_which_wrong")
        theirs = get("equal_coverage/patram_one_pass_accept_all/of_which_wrong")
        checked_theirs = get("equal_coverage/patram_one_pass_our_checks/of_which_wrong")
        same_coverage = (f"Held to the same number of accepted fields as Bahi: wrong among them, "
                         f"Bahi {ours}; one Patram pass {theirs}; with our checks {checked_theirs}.")

    rupees = float(get(f"perf/cost.json#measured/model_id={BUILD}/electricity_inr"))
    refused = fill.not_publishable(sources)
    return {
        "draft": refused or ([] if test else [f"the tables are for the {split} split"]),
        "split": split, "bills": bills, "what": what, "rows": rows, "wrong": wrong, "fields": fields,
        "clean_sent": clean_sent, "clean": clean, "names": names, "accepted_wrong": accepted_wrong,
        "late": late, "repair": repair, "benchmark": benchmark, "official": official, "same_coverage": same_coverage,
        "tables": tables, "tables_wrong": tables_wrong, "planted": planted, "missed": missed,
        "gap_say": spoken(percent(single["silent"])), "gap_show": single["silent"],
        "checked_silent": checked["silent"],
        "checked_clean": get("headline/patram_one_pass_our_checks/clean_bills_sent_to_a_person"),
        "laptop": float(get("perf/cost.json#assumptions/laptop/value")) / 1e5,
        "rupees": rupees, "rupees_say": f"{spoken_count(round(rupees))} rupees",
        "results_say": say,
        "results_caption": f"Measured on {what}",
        "failures_say": fail,
        "failures_caption": "What still goes wrong",
    }
