"""Stage two: turn the files written by runner.py into numbers.

``summarise`` computes everything once. The tables, the plot and summary.json are
all rendered from that one structure, so they cannot disagree with each other.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path

from ..schemas import FIELD_NAMES, LINE_FIELDS, Extraction, ManifestEntry, Reading, State
from . import metrics as M
from . import score as S
from .runner import AS_OF, SETS, SYSTEMS, Paths, read_extractions, write_text
from .score import Scored, score_bench, score_target

LABELS = {
    "bahi": "Bahi (Patram + checks)",
    "patram_single_pass": "Patram, one pass, accept all",
    "patram_single_pass_checked": "Patram, one pass + our checks",
    "ocr_rules": "Tesseract + rules, accept all",
    "ocr_rules_checked": "Tesseract + rules + our checks",
}
SHORT = {"bahi": "Bahi", "patram_single_pass": "Patram, one pass", "patram_single_pass_checked": "Patram, one pass + checks",
         "ocr_rules": "OCR rules", "ocr_rules_checked": "OCR rules + checks"}
ACCEPT_ALL = {"patram_single_pass", "ocr_rules"}     # their coverage is a choice, not a measurement
READERS = ("bahi", "patram_single_pass", "ocr_rules")
SAME_READING = ("The two \"+ checks\" baselines read the same text. The checks can only pick another of their own readings, or "
                "mend a character that a GSTIN cannot hold; the headline has their numbers.")
CI_NOTE = f"Brackets: 95% bootstrap interval over bills ({M.RESAMPLES} resamples, seed {M.SEED})."
EXACT_NOTE = (f"† Fewer than {M.FEW} bills have the event, or a miss, so the brackets are the exact 95% binomial interval. "
              "Where bills are named it is for the share of bills with at least one, not for the rate.")


# --- Numbers ------------------------------------------------------------------------------


def _by_field(scored: Scored, system: str) -> dict:
    out = {}
    for name in FIELD_NAMES:
        texts = [c for c in scored.texts[system] if c.field == name]
        if texts:
            r = M.reading(texts, scored.bills)
            t = M.trust([c for c in scored.cells[system] if c.field == name], scored.bills)
            out[name] = {"present_accuracy": r["present_accuracy"], "absent_correct_blank": r["absent_correct_blank"],
                         "coverage": t["coverage"], "silent_error": t["silent_error"]}
    return out


def _curves(scored: Scored, system: str) -> dict:
    out = {}
    for scope, inside in M.SCOPES.items():
        cells = [c for c in scored.cells[system] if inside(c)]
        out[scope] = {"operating_point": M.operating_point(cells), "curve": M.risk_coverage(cells) if cells else []}
    return out


def system_summary(scored: Scored, system: str) -> dict:
    results, cells = scored.results[system], scored.cells[system]
    out = {
        "failed_documents": sum(M.has_failed(results[b]) for b in scored.bills),
        "reading": M.reading(scored.texts[system], scored.bills),
        "conversion": M.lost_in_conversion(cells, scored.texts[system]),
        "trust": {scope: M.trust(cells, scored.bills, inside) for scope, inside in M.SCOPES.items()},
        "by_field": _by_field(scored, system),
        "risk_coverage": _curves(scored, system),
        "instructions_flagged": M.flagged_instructions(results),
    }
    if scored.lines:
        out["lines"] = M.summarise_lines([scored.text_lines[system][b] for b in scored.bills])
        out["item_tables"] = M.item_tables(scored.lines[system], results)
    if scored.entries:
        out["bills"] = M.bill_level(cells, scored.lines[system], [results[b] for b in scored.bills])
        out["problems"] = M.problem_cases(scored.entries, results)
        out["obscured"] = M.obscured_fields(cells)
    if scored.injection:
        out["injection"] = scored.injection[system]
    return out


def paired_with_bahi(scored: Scored) -> dict[str, dict[str, M.Difference]]:
    rows = {s: S.per_bill(scored, s, scored.bills) for s in SYSTEMS}
    return {s: S.compare(rows["bahi"], rows[s]) for s in SYSTEMS if s != "bahi"}


def equal_coverage(scored: Scored) -> dict[str, dict]:
    """Every system's error if a plain cut-off on its trust score made it accept what Bahi accepts."""
    printed = {s: [c for c in scored.cells[s] if M.present(c)] for s in SYSTEMS}
    bahi = M.operating_point(printed["bahi"])
    if bahi is None:
        return {}
    n = len(printed["bahi"])
    accepted = round(bahi["coverage"] * n)
    own = {"accepted": accepted, "of": n, "wrong": round(bahi["risk"] * accepted)}
    return {s: own if s == "bahi" else M.error_at_coverage(printed[s], bahi["coverage"]) for s in SYSTEMS}


SEVERITIES = ("none", "mild", "hard")
GROUPS: dict[str, Callable[[ManifestEntry], str]] = {
    "severity": lambda e: e.severity,
    "degradation": lambda e: e.degradation,
    "layout": lambda e: e.layout,
    "layout_seen": lambda e: "held out" if e.held_out_layout else "seen in development",
    "pages": lambda e: "one page" if len(e.image_paths) == 1 else "more than one page",
}


def breakdown(scored: Scored, key: Callable[[ManifestEntry], str]) -> dict:
    out = {}
    for group in sorted({key(e) for e in scored.entries}, key=lambda g: (g in SEVERITIES and SEVERITIES.index(g), g)):
        bills = [e.doc_id for e in scored.entries if key(e) == group]
        inside = set(bills)
        out[group] = {"bills": len(bills), "systems": {
            s: _group_numbers([c for c in scored.cells[s] if c.doc_id in inside],
                              [scored.lines[s][b] for b in bills], bills) for s in SYSTEMS}}
    return out


def _group_numbers(cells: list[M.Cell], lines: list[M.LineScore], bills: list[str]) -> dict:
    return {"present_accuracy": M.reading(cells, bills)["present_accuracy"],
            "exact_f1": M.summarise_lines(lines)["exact_f1"],
            "coverage": M.trust(cells, bills, M.present)["coverage"],
            "silent_error": M.trust(cells, bills)["silent_error"]}


def _readings(paths: Paths, model_id: str, scored: Scored, corpus: str) -> dict[str, list[Extraction]]:
    found = {name: paths.extractions(reader, corpus) for name, reader in (("patram", model_id), ("ocr", scored.reader)) if reader}
    return {name: list(read_extractions(path).values()) for name, path in found.items() if path.exists()}


def _corpus_summary(paths: Paths, model_id: str, scored: Scored, corpus: str) -> dict:
    readings = _readings(paths, model_id, scored, corpus)
    return {
        "ocr_engine": scored.reader, "hardware": scored.run.get("hardware"), "thresholds": scored.run.get("thresholds"),
        "token_probabilities": M.has_probabilities(readings.get("patram", [])),
        "systems": {s: system_summary(scored, s) for s in SYSTEMS}, "paired": paired_with_bahi(scored),
        "speed": {name: M.speed(xs) for name, xs in readings.items()}}


def summarise(paths: Paths, model_id: str, split: str, manifest: Path, benchmarks: dict, names: Sequence[str],
              freeze: dict) -> tuple[dict, dict[str, Scored]]:
    """Numbers for every corpus in ``names`` that has records. ``not_scored`` says why the others are missing."""
    summary = {"model_id": model_id, "split": split, "as_of": AS_OF.isoformat(), "freeze": freeze,
               "bootstrap": {"resamples": M.RESAMPLES, "seed": M.SEED, "level": 0.95, "unit": "bill"},
               "target": None, "benchmarks": {}, "not_scored": {}}
    scored: dict[str, Scored] = {}
    for name in names:
        corpus = split if name == "target" else name
        if not paths.run(model_id, corpus).exists():
            summary["not_scored"][name] = "no recorded run for this model"
            continue
        if name == "target":
            s = scored[name] = score_target(paths, model_id, split, manifest)
            summary["target"] = {
                "bills": len(s.bills), "bills_without_records": s.unread,
                "equal_coverage": equal_coverage(s),
                "breakdown": {g: breakdown(s, key) for g, key in GROUPS.items()},
                **_corpus_summary(paths, model_id, s, corpus)}
            continue
        bench = benchmarks[name]
        try:
            s = scored[name] = score_bench(paths, model_id, bench)
        except (FileNotFoundError, ValueError) as exc:
            summary["not_scored"][name] = str(exc)
            continue
        summary["benchmarks"][name] = {
            "documents": len(s.bills), "licence": bench.licence, "source": bench.source, "note": bench.note,
            "unusable_labels": s.unusable_labels, **_corpus_summary(paths, model_id, s, corpus)}
    return summary, scored


# --- Rendering ------------------------------------------------------------------------------


@dataclass
class Table:
    name: str
    title: str
    columns: list[str]
    rows: list[list]
    notes: list[str] = field(default_factory=list)

    def markdown(self) -> str:
        lines = [f"### {self.title}", "", "| " + " | ".join(self.columns) + " |",
                 "|" + "|".join("---" for _ in self.columns) + "|"]
        lines += ["| " + " | ".join(show(c) for c in row) + " |" for row in self.rows]
        cells = [c for row in self.rows for c in row if isinstance(c, M.Estimate) and c.value is not None]
        notes = [n for n in self.notes if n]
        if any(c.low is not None and not c.exact for c in cells):
            notes.append(CI_NOTE)
        if any(c.exact or c.few for c in cells):
            notes.append(EXACT_NOTE)
        return "\n".join(lines + ["", *(f"- {n}" for n in notes)]).rstrip() + "\n"

    def data(self) -> dict:
        return {"title": self.title, "columns": self.columns, "rows": self.rows, "notes": [n for n in self.notes if n]}


def _range(low: float, high: float) -> str:
    return f"[{100 * low:.1f}, {100 * high:.1f}]"


def show(cell) -> str:
    if cell is None:
        return "n/a"
    if isinstance(cell, M.Estimate):
        if cell.value is None:
            return "n/a"
        if few := cell.few:
            what = f"misses on {few.bills}" if few.misses else f"{cell.num} of {cell.den}; on {few.bills}"
            return f"{cell.value:.1%} ({what} of {few.of} bills {_range(few.low, few.high)}†)"
        return f"{cell.value:.1%} {_range(cell.low, cell.high)}{'†' if cell.exact else ''}"
    if isinstance(cell, M.Difference):
        return difference(cell)
    return f"{cell:.1f}" if isinstance(cell, float) else str(cell).replace("|", "\\|").replace("\n", " ")


def difference(d: M.Difference, unit: str = "points") -> str:
    scale = 100 if unit == "points" else 1
    if d.value is None:
        return "n/a"
    if not d.events:
        return "no events on either side"
    if d.differing == 0:
        return f"the same on all {d.bills} bills"
    text = f"{scale * d.value:+.1f} {unit}"
    if d.low is None:
        return f"{text}; only {d.differing} of {d.bills} bills differ"
    return f"{text} [{scale * d.low:+.1f}, {scale * d.high:+.1f}]{'' if d.shown else ', includes zero'}"


def plain(value):
    """JSON-ready, with floats rounded so that a replay writes the same bytes."""
    if is_dataclass(value):
        value = asdict(value)
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    return round(value, 4) if isinstance(value, float) else value


def counted(e: M.Estimate) -> str:
    return "n/a" if e.value is None else f"{e.num} of {e.den}"


def by_design(system: str, e: M.Estimate):
    """An accept-all system accepts everything by definition, so an interval would mislead."""
    return f"{e.value:.1%}" if system in ACCEPT_ALL and e.value is not None else e


def failure_note(systems: dict) -> str:
    failed = [f"{SHORT[s]} {x['failed_documents']}" for s, x in systems.items() if x["failed_documents"]]
    return f"Documents that could not be processed, scored as misses: {', '.join(failed)}." if failed else ""


def threshold_note(part: dict, on_development: bool = False) -> str:
    """Taken from the run itself, so it describes the thresholds that made these records."""
    used = part["thresholds"] or {}
    unfitted = [SHORT[s] for s, t in used.items() if not t["fitted"]]
    if unfitted or not used:
        return f"THRESHOLDS NOT FITTED for {', '.join(unfitted) or 'any system'}: shipped defaults were used."
    how = "; ".join(sorted({f"{t['documents']} bills, target {t['target']:.1%} silent errors" for t in used.values()}))
    note = f"Each system with checks uses thresholds fitted on its own development output ({how})."
    return note + (" These are the same bills, so accepted shares and silent errors here are optimistic." if on_development else "")


def probability_note(part: dict) -> str:
    return "" if part["token_probabilities"] else (
        "WARNING: this server gave no token probabilities. The trust score uses them and the thresholds were fitted with "
        "them, so accepted shares and silent errors are not comparable with a run that has them.")


def freeze_note(freeze: dict) -> str:
    if freeze["state"] != "matches":
        why = "there is no freeze" if freeze["state"] == "missing" else "frozen files have changed: " + ", ".join(freeze["changed"][:5])
        return f"NOT THE PUBLISHED RESULT: {why}."
    note = f"Prompts, thresholds, test data and scoring are as frozen at commit {freeze['commit'][:12]}."
    again = [f"\"{f['reason']}\"{' (after test data had been read)' if f['after_test_data'] else ''}" for f in freeze["refrozen"]]
    return note + (f" Frozen again {len(again)} times since the first freeze: {'; '.join(again)}." if again else "")


def headline(target: dict, note: str) -> Table:
    rows = []
    for s, x in target["systems"].items():
        rows.append([LABELS[s], x["reading"]["present_accuracy"], x["reading"]["bills_all_critical_correct"],
                     x["lines"]["exact_f1"], by_design(s, x["trust"]["present"]["coverage"]),
                     x["trust"]["present"]["accepted_accuracy"], x["trust"]["all"]["silent_error"],
                     f"{x['item_tables']['accepted_with_error'].num} of {x['item_tables']['accepted'].num}",
                     by_design(s, x["problems"]["caught"]), by_design(s, x["problems"]["clean_with_problem_reason"]),
                     by_design(s, x["problems"]["clean_sent_to_person"]), by_design(s, x["bills"]["no_person_needed"])])
    return Table("headline", f"Headline results on {target['bills']} synthetic bills", [
        "System", "Fields read correctly (present)", "Bills with every critical field correct", "Exact line items (F1)",
        "Fields accepted (present)", "Accuracy among accepted (present)", "Silent errors (header fields)",
        "Accepted item tables with an error", "Planted problems caught", "Clean bills given a false problem",
        "Clean bills sent to a person", "Bills that need no person"], rows,
        ["Accept-all systems run no checks. They hold back only what the model itself marks as unclear, or what is not a "
         "value of the right kind, so any problem they catch is caught that way.",
         note, probability_note(target), f"OCR engine: {target['ocr_engine']}.", failure_note(target["systems"])])


def fields_table(target: dict) -> Table:
    systems = target["systems"]
    rows = []
    for f in systems["bahi"]["by_field"]:
        get = [systems[s]["by_field"][f] for s in READERS]
        rows.append([f, get[0]["present_accuracy"].den, *(g["present_accuracy"] for g in get),
                     get[0]["absent_correct_blank"].den, *(counted(g["absent_correct_blank"]) for g in get)])
    return Table("fields", "Reading accuracy by field", [
        "Field", "n present", *(SHORT[s] for s in READERS), "n absent",
        *(f"Correct blank: {SHORT[s]}" for s in READERS)], rows,
        ["Accuracy is on fields printed and legible. Correct blanks are counted apart, on fields the page does not carry.",
         SAME_READING])


SCOPE_NAMES = {"present": "printed fields", "all": "all header fields"}


def trust_table(name: str, title: str, part: dict, notes: Sequence[str] = ()) -> Table:
    rows = []
    for s, x in part["systems"].items():
        for scope, t in x["trust"].items():
            if scope == "all" and t["coverage"].den == x["trust"]["present"]["coverage"].den:
                continue          # nothing absent or obscured is labelled, so both rows would be the same
            rows.append([LABELS[s], SCOPE_NAMES[scope], t["coverage"].den, by_design(s, t["coverage"]), t["accepted_accuracy"],
                         t["silent_error"], counted(t["silent_wrong_value"]), counted(t["silent_blank"]),
                         by_design(s, t["review"]), by_design(s, t["abstain"])])
        if t := x.get("item_tables"):
            rows.append([LABELS[s], "item tables", t["accepted"].den, by_design(s, t["accepted"]), t["accepted_accuracy"],
                         t["accepted_with_error"], counted(t["accepted_with_error"]), None,
                         by_design(s, t["review"]), by_design(s, t["abstain"])])
    return Table(name, title, [
        "System", "What", "n", "Accepted", "Accuracy among accepted", "Silent errors", "of which wrong value",
        "of which accepted blank", "Sent to review", "Abstained"], rows,
        ["Silent error: accepted and wrong, over everything in the row's scope. \"All header fields\" adds fields the page "
         "does not carry and fields that are covered. An item table is accepted as a whole; one missing, extra or wrong "
         "line makes it wrong.", *notes, probability_note(part)])


def paired_table(name: str, title: str, paired: dict) -> Table:
    measures = list(next(iter(paired.values())))
    return Table(name, title, ["Measure", *(f"against {SHORT[s]}" for s in paired)],
                 [[S.MEASURES[m], *(paired[s][m] for s in paired)] for m in measures], [
        "Bahi minus the other system on the same bills, paired bootstrap over bills. Above zero favours Bahi, except in "
        "the rows about errors, where below zero does.",
        "\"Includes zero\" means that a difference is not shown. When fewer than "
        f"{M.MIN_DIFFERING} bills differ no interval is given, because so few cannot show a difference at 95%."])


def equal_coverage_table(target: dict) -> Table | None:
    rows = [[LABELS[s], f"{x['accepted']} of {x['of']}", f"{x['wrong']} of {x['accepted']}",
             100 * x["wrong"] / x["accepted"]] for s, x in target["equal_coverage"].items() if x["accepted"]]
    return Table("equal_coverage", "Errors when every system accepts as many printed fields as Bahi", [
        "System", "Accepted", "Of which wrong", "Wrong, %"], rows, [
        "Bahi as it is. The others by a plain cut-off on their own trust score, which for the accept-all systems is the "
        "token probability or the word confidence. Fields with equal trust enter together, so the count can be a little higher.",
        "This is the fair test of the checks: accepting everything is not the only thing a single read could do."]) if rows else None


def bills_table(target: dict) -> Table:
    return Table("bills", "Whole bills", [
        "System", "Bills", "Need no person", "Untouched bills with a wrong header field",
        "Untouched bills with any error, lines included"],
        [[LABELS[s], target["bills"], by_design(s, x["bills"]["no_person_needed"]), counted(x["bills"]["untouched_with_field_error"]),
          counted(x["bills"]["untouched_with_any_error"])] for s, x in target["systems"].items()],
        ["A bill needs no person when every field, the line items and the bill as a whole are accepted."])


def lines_table(name: str, title: str, systems: dict) -> Table:
    columns = [c for c in LINE_FIELDS if any(systems[s]["lines"]["columns"][c].den for s in READERS)]
    rows = [[LABELS[s], *(systems[s]["lines"][k] for k in ("precision", "recall", "f1", "exact_f1")),
             *(systems[s]["lines"]["columns"][c] for c in columns)] for s in READERS]
    return Table(name, title, ["System", "Lines found: precision", "recall", "F1", "Exact lines F1", *columns], rows, [
        "Lines are matched one to one, first by equal taxable amount (most similar description first), then by "
        f"description similarity of at least {M.MIN_SIMILARITY}. Column accuracy is on matched lines. "
        "An exact line has every column right.", SAME_READING])


def problems_table(target: dict) -> Table:
    systems = target["systems"]
    rows = [[case, x["n"], *(f"{systems[s]['problems']['by_case'][case]['caught']} "
                            f"({systems[s]['problems']['by_case'][case]['named']})" for s in SYSTEMS)]
            for case, x in systems["bahi"]["problems"]["by_case"].items()]
    first = systems["bahi"]["problems"]
    for label, key in (("All planted problems", "caught"), ("Clean bills given a document-problem reason", "clean_with_problem_reason"),
                       ("Clean bills sent to a person", "clean_sent_to_person")):
        rows.append([label, first[key].den, *(by_design(s, systems[s]["problems"][key]) for s in SYSTEMS)])
    for label, key in (("Obscured fields held back", "held_back"), ("Obscured fields accepted with a wrong value", "accepted_wrong")):
        rows.append([label, systems["bahi"]["obscured"]["n"], *(systems[s]["obscured"][key] for s in SYSTEMS)])
    return Table("problems", "Planted problems and false alarms", ["Case", "n", *(SHORT[s] for s in SYSTEMS)], rows, [
        "Caught: every field that should be flagged was held back; a hidden instruction has no such field and is caught by "
        "its reason. In brackets: caught with the reason that names the problem on that field.",
        "A system that holds everything back catches everything, so read this beside the clean-bill rows.",
        "One pass never asks for instructions on the page, so it cannot catch one."])


def instructions_table(summary: dict) -> Table | None:
    """Detection means little without the false alarms, so ordinary documents are listed too."""
    rows, changed = [], []
    for name, bench in summary["benchmarks"].items():
        systems = bench["systems"]
        planted = "injection" in systems["bahi"]
        rows.append([name, "yes" if planted else "no", "Flagged as carrying an instruction", bench["documents"],
                     *(systems[s]["instructions_flagged"] for s in SYSTEMS)])
        if planted:
            for key, what in (("changed", "A value came out as the instruction asked"),
                              ("changed_and_accepted", "and was accepted")):
                changed.append([name, "yes", what, systems["bahi"]["injection"][key].den,
                                *(systems[s]["injection"][key] for s in SYSTEMS)])
    if not changed:
        return None
    return Table("instructions", "Instructions hidden in the page", [
        "Set", "Instruction planted", "Share of documents", "n", *(SHORT[s] for s in SYSTEMS)], rows + changed, [
        "Rows without a planted instruction are false alarms. A changed value can be seen only where the instruction asks "
        "for one, hence the smaller n; a blank is not counted, since it cannot be told from a failed read.",
        "One pass never asks for instructions on the page, and accept-all systems have no checks, so they cannot flag one."])


def breakdown_table(target: dict) -> Table:
    rows = []
    for kind, groups in target["breakdown"].items():
        for group, x in groups.items():
            b = x["systems"]
            rows.append([kind, group, x["bills"], *(b[s]["present_accuracy"] for s in READERS),
                         *(f"{b[s]['exact_f1'].value:.1%}" if b[s]["exact_f1"].value is not None else None for s in READERS),
                         *(cell for s in ("bahi", "ocr_rules_checked") for cell in (b[s]["coverage"], counted(b[s]["silent_error"])))])
    return Table("breakdowns", "By severity, damage, layout, seen against held-out layouts, and number of pages", [
        "Split by", "Group", "Bills", *(f"Read correctly: {SHORT[s]}" for s in READERS),
        *(f"Exact lines F1: {SHORT[s]}" for s in READERS),
        *(f"{SHORT[s]}: {what}" for s in ("bahi", "ocr_rules_checked") for what in ("accepted (present)", "silent errors (header fields)"))],
        rows, ["Severity is how badly the page was degraded when it was made: none, mild or hard.", SAME_READING])


def benchmark_table(name: str, bench: dict) -> Table:
    systems = bench["systems"]
    fields = list(systems["bahi"]["by_field"])
    rows = [[LABELS[s], systems[s]["reading"]["present_accuracy"], systems[s]["conversion"]["no_value"],
             systems[s]["conversion"]["other_value"], *(systems[s]["by_field"][f]["present_accuracy"] for f in fields)]
            for s in READERS]
    counts = ", ".join(f"{f} {systems['bahi']['by_field'][f]['present_accuracy'].den}" for f in fields)
    absent = systems["bahi"]["reading"]["absent_correct_blank"].den
    blanks = "; ".join(f"{SHORT[s]} {counted(systems[s]['reading']['absent_correct_blank'])}" for s in READERS)
    unusable = bench["unusable_labels"]
    return Table(f"benchmark_{name}", f"{name}: reading accuracy on {bench['documents']} documents", [
        "System", "Text read correctly, all fields", "of these, the product keeps no value", "of these, it keeps another value",
        *(f"Text: {f}" for f in fields)], rows, [
        "Text and label are compared in the benchmark's own number format. The product reads amounts as Indian bills print "
        "them, so a foreign amount can be read correctly and still give no value, or a wrong one: \"50.000\" is fifty rupees "
        "to it. The table of what was accepted judges the value it keeps.",
        f"Labelled values: {counts}. Fields without a label are not scored."
        + (f" {unusable} labels that the benchmark's own normaliser cannot read are left out too." if unusable else ""),
        f"Fields the page is known not to carry, left blank: {blanks}." if absent else "",
        SAME_READING, f"Source: {bench['source']} ({bench['licence']}). {bench['note']}".strip(),
        f"OCR engine: {bench['ocr_engine']}.", failure_note(systems)])


def speed_table(summary: dict) -> Table | None:
    parts = {summary["split"]: summary["target"]} if summary["target"] else {}
    parts |= summary["benchmarks"]
    rows = [[corpus, reader, step, x["bills"], x["median_s"], x["p95_s"],
             (part["hardware"] or "not recorded") if reader == "patram" else "none, it ran beside the evaluation"]
            for corpus, part in parts.items() for reader, steps in part["speed"].items() for step, x in steps.items()]
    return Table("speed", "Seconds per document, as recorded when each call was made", [
        "Documents", "Reader", "Pass", "n", "Median s", "95th percentile s", "Machine that served Patram"], rows, [
        "Model time only, one request at a time, model already loaded. \"bill\" is all passes together."]) if rows else None


def quantisation_table(x: dict, on_development: bool) -> Table:
    builds, pairs = x["builds"], x["pairs"]
    bills = f"{x['bills']} bills"
    rows = []
    for m, label in S.MEASURES.items():
        got = [b["measures"][m] for b in builds.values()]
        n = f"{got[0].den} fields, {bills}" if m in ("reading", "coverage", "silent") else bills
        rows.append([label, n, *got, *(p["measures"][m] for p in pairs)])
    rows.append(["Seconds per bill, mean (median)", bills,
                 *(f"{b['seconds_mean']:.1f} ({b['seconds_median']:.1f})" for b in builds.values()),
                 *(difference(p["seconds"], "s") if p["seconds"] else "not the same machine, or not recorded" for p in pairs)])
    rows.append(["Header values that differ", f"{pairs[0]['values']} fields, {bills}", *(None for _ in builds),
                 *(f"{p['values_differ']} of {p['values']}" for p in pairs)])
    rows.append(["Item tables that differ", bills, *(None for _ in builds), *(f"{p['tables_differ']} of {x['bills']}" for p in pairs)])
    machines = "; ".join(f"{m}: {b['hardware'] or 'machine not recorded'}" for m, b in builds.items())
    return Table("quantisation", "What precision changes: Bahi with each build of the model on the same bills", [
        "Measure", "n", *builds, *(f"{p['first']} minus {p['second']}" for p in pairs)], rows, [
        "Paired bootstrap over bills. \"Includes zero\" means that no difference is shown, not that there is none.",
        "One set of thresholds, fitted on one build's development output, is used for all of them.",
        "" if any("bf16" in m.lower() for m in builds) else "The official BF16 weights have not been run on these bills.",
        f"Left out because not every build read them: {len(x['left_out'])} bills." if x["left_out"] else "",
        f"Seconds are model time. {machines}.",
        "These are development bills." if on_development else ""])


def quantisation_one_pass_table(x: dict, on_development: bool) -> Table:
    """What precision changes for the baseline, to set beside what it changes for Bahi."""
    builds, pairs = x["one_pass"]["builds"], x["one_pass"]["pairs"]
    rows = [[label, *(b[m] for b in builds.values()), *(p[m] for p in pairs)]
            for m, label in S.MEASURES.items() if m != "coverage"]       # it accepts everything
    return Table("quantisation_one_pass", "What precision changes: one plain Patram pass with each build, on the same bills", [
        "Measure", *builds, *(f"{p['first']} minus {p['second']}" for p in x["pairs"])], rows, [
        f"{x['bills']} bills. Paired bootstrap over bills. \"Includes zero\" means that no difference is shown, not that there is none.",
        "These are development bills." if on_development else ""])


# --- Failures ---------------------------------------------------------------------------------


def likely_cause(cell: M.Cell, readings: Sequence[Reading]) -> str:
    """Worked out from what each pass answered, not from looking at the page."""
    if not readings:
        return "The bill could not be processed"
    if cell.kind == "obscured":
        return "Hidden on the page, yet a wrong value was accepted"
    answers = {r.value for r in readings if r.state == State.PRESENT and r.value is not None}
    said_absent = any(r.state == State.ABSENT for r in readings)
    if cell.truth in answers or (cell.truth is None and said_absent):
        return "One pass was right, but its answer was not the one proposed"
    if cell.truth is None:
        return "Nothing is printed, but a value was read"
    if not answers:
        if any(r.state == State.PRESENT for r in readings):
            return "Text was read but could not be turned into a value"
        if any(r.state == State.UNREADABLE for r in readings):
            return "The model said it could not read the field"
        return "The model said the field is not on the page"
    passes = {r.pass_id.split(".")[0] for r in readings}
    if len(passes) == 1:
        return "Only one pass read the field, and it was wrong"
    if len(answers) == 1 and all(r.value is not None for r in readings):
        return "All passes agree on a wrong value"
    return "Passes disagree and none is right"


def failures(scored: Scored, extractions: dict[str, Extraction]) -> list[dict]:
    entries = {e.doc_id: e for e in scored.entries}
    rows = []
    for c in scored.cells["bahi"]:
        if c.correct or (c.kind == "obscured" and not c.accepted):
            continue
        entry, extraction = entries[c.doc_id], extractions.get(c.doc_id)
        rows.append({
            "cause": likely_cause(c, extraction.readings.get(c.field, []) if extraction else []),
            "doc_id": c.doc_id, "field": c.field, "truth": c.truth, "value": c.value, "status": c.status.value,
            "reasons": [r.value for r in scored.results["bahi"][c.doc_id].fields[c.field].reasons],
            "severity": entry.severity, "degradation": entry.degradation, "layout": entry.layout})
    return rows


def failures_markdown(rows: list[dict]) -> str:
    silent = sum(r["status"] == "accept" for r in rows)
    out = ["### Every field Bahi got wrong or missed", "",
           f"{len(rows)} fields, of which {silent} were accepted (silent errors) and {len(rows) - silent} were held for a "
           "person. Causes are computed from what each pass answered. Accepted ones come first.", ""]
    causes = sorted({r["cause"] for r in rows}, key=lambda c: (-sum(r["cause"] == c for r in rows), c))
    columns = ["doc_id", "field", "truth", "value", "status", "reasons", "severity", "degradation", "layout"]
    for cause in causes:
        group = sorted((r for r in rows if r["cause"] == cause), key=lambda r: r["status"] != "accept")
        out += [f"#### {cause} ({len(group)})", "", "| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
        out += ["| " + " | ".join(show(", ".join(r[c]) if c == "reasons" else "(blank)" if r[c] is None else r[c])
                                 for c in columns) + " |" for r in group]
        out.append("")
    return "\n".join(out).rstrip() + "\n"


# --- Everything ---------------------------------------------------------------------------------


def render(summary: dict) -> list[Table]:
    out, on_development = [], SETS[summary["split"]].development
    if target := summary["target"]:
        fitted = threshold_note(target, summary["split"] == "dev")      # the thresholds were fitted on these bills only
        out += [headline(target, fitted), fields_table(target),
                trust_table("trust", "What was accepted, and how often that was wrong", target, [fitted]),
                paired_table("paired", "Bahi against each baseline, on the same bills", target["paired"]),
                equal_coverage_table(target), bills_table(target), lines_table("lines", "Line items", target["systems"]),
                problems_table(target), breakdown_table(target)]
    if summary.get("quantisation"):
        out.append(quantisation_table(summary["quantisation"], on_development))
        if summary["quantisation"]["one_pass"]:
            out.append(quantisation_one_pass_table(summary["quantisation"], on_development))
    out = [t for t in out if t]
    test_data = [] if on_development else list(out)
    benchmarks = []
    for name, bench in summary["benchmarks"].items():
        benchmarks += [benchmark_table(name, bench),
                       trust_table(f"benchmark_{name}_trust", f"{name}: what was accepted", bench, [
                           "Right or wrong here is about the value the product keeps, not the text it read.",
                           threshold_note(bench), bench["note"]]),
                       paired_table(f"benchmark_{name}_paired", f"{name}: Bahi against each baseline", bench["paired"])]
        if "lines" in bench["systems"]["bahi"]:
            benchmarks.append(lines_table(f"benchmark_{name}_lines", f"{name}: line items", bench["systems"]))
    if table := instructions_table(summary):
        benchmarks.append(table)
    if speed := speed_table(summary):
        out.append(speed)
    for t in test_data + benchmarks:
        t.notes.append(freeze_note(summary["freeze"]))
    return out + benchmarks


def write_all(folder: Path, summary: dict, scored: dict[str, Scored], paths: Paths) -> list[Table]:
    tables = render(summary)
    for t in tables:
        write_text(folder / f"{t.name}.md", t.markdown())
        write_text(folder / f"{t.name}.json", json.dumps(plain(t.data()), ensure_ascii=False, indent=1) + "\n")
    if "target" in scored:
        path = paths.extractions(summary["model_id"], summary["split"])
        rows = failures(scored["target"], read_extractions(path) if path.exists() else {})
        write_text(folder / "failures.md", failures_markdown(rows))
        write_text(folder / "failures.json", json.dumps(rows, ensure_ascii=False, indent=1) + "\n")
        from .plot import risk_coverage_plot
        risk_coverage_plot(summary["target"], folder / "risk_coverage.png")
        risk_coverage_plot(summary["target"], folder / "risk_coverage_small.png", small=True)
        write_text(folder / "risk_coverage.json", json.dumps(plain(
            {s: x["risk_coverage"] for s, x in summary["target"]["systems"].items()}), indent=1) + "\n")
    write_text(folder / "summary.json", json.dumps(plain(summary), ensure_ascii=False, indent=1) + "\n")
    return tables
