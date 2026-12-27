"""Stage two: turn the files written by runner.py into numbers.

``summarise`` computes everything once. The tables, the plot and summary.json are
all rendered from that one structure, so they cannot disagree with each other.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path

from ..schemas import FIELD_NAMES, LINE_FIELDS, BillResult, Extraction, ManifestEntry, Reading, State, read_manifest
from . import metrics as M
from .runner import AS_OF, SYSTEMS, Paths, read_extractions, read_records, write_text

LABELS = {
    "bahi": "Bahi (Patram + checks)",
    "patram_single_pass": "Patram, one pass, accept all",
    "ocr_rules": "Tesseract + rules, accept all",
    "ocr_rules_checked": "Tesseract + rules + our checks",
}
SHORT = {"bahi": "Bahi", "patram_single_pass": "Patram, one pass", "ocr_rules": "OCR rules",
         "ocr_rules_checked": "OCR rules + checks"}
ACCEPT_ALL = {"patram_single_pass", "ocr_rules"}     # their coverage is a choice, not a measurement
EXACT_NOTE = "† never (or always) happened; the limit shown is the exact 95% binomial limit over bills."
CI_NOTE = f"Brackets: 95% bootstrap interval over bills ({M.RESAMPLES} resamples, seed {M.SEED})."


# --- Loading ---------------------------------------------------------------------------


@dataclass
class Scored:
    """One corpus, scored for every system."""
    bills: list[str]
    cells: dict[str, list[M.Cell]]
    lines: dict[str, dict[str, M.LineScore]]
    results: dict[str, dict[str, BillResult]]
    entries: list[ManifestEntry] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)      # in the manifest but not in the records
    reader: str = ""                                     # the OCR engine
    unusable_labels: int = 0                             # benchmark labels its own normaliser cannot read


def _records(paths: Paths, model_id: str, corpus: str) -> dict[str, dict[str, BillResult]]:
    results = {s: read_records(paths.records(model_id, corpus, s)) for s in SYSTEMS}
    if len({frozenset(r) for r in results.values()}) != 1:
        raise ValueError(f"{corpus}: the systems were not run on the same documents")
    return results


def score_target(paths: Paths, model_id: str, split: str, manifest: Path) -> Scored:
    results = _records(paths, model_id, split)
    listed = {e.doc_id: e for e in read_manifest(manifest, split)}
    unknown = set(results["bahi"]) - set(listed)
    if unknown:
        raise ValueError(f"{split}: records for bills that are not in the manifest: {sorted(unknown)[:5]}")
    entries = [e for d, e in listed.items() if d in results["bahi"]]
    return Scored(
        bills=[e.doc_id for e in entries],
        cells={s: [c for e in entries for c in M.score_bill(e, r[e.doc_id])] for s, r in results.items()},
        lines={s: {e.doc_id: M.score_lines([M.line_values(x) for x in e.lines],
                                           [M.line_values(x) for x in r[e.doc_id].lines]) for e in entries}
               for s, r in results.items()},
        results=results, entries=entries, unread=sorted(set(listed) - set(results["bahi"])),
        reader=_reader(results))


def score_bench(paths: Paths, model_id: str, bench) -> Scored:
    run = json.loads(paths.run(model_id, bench.name).read_text(encoding="utf-8"))
    results = _records(paths, model_id, bench.name)
    docs = [d for d in bench.load(run["documents"], run["seed"]) if d.doc_id in results["bahi"]]
    if len(docs) != len(results["bahi"]):
        raise ValueError(f"{bench.name}: {len(results['bahi'])} records but {len(docs)} matching documents")

    def norm(column: str, text):
        return bench.normalise.get(column, LINE_FIELDS[column])(text) if text is not None else None

    def labelled(line: dict[str, str]) -> M.Line:
        return {c: v for c, label in line.items() if (v := norm(c, label)) is not None}

    line_columns = [c for c in LINE_FIELDS if c in bench.normalise]

    def read(item) -> M.Line:
        lost = [c for c in line_columns if item.raw.get(c) is None and getattr(item, c) is not None]
        if lost:
            raise ValueError(f"{bench.name}: a line has a value but no raw text for {', '.join(lost)}")
        return {c: norm(c, item.raw.get(c)) for c in line_columns}

    def line_scores(by_doc):
        return {d.doc_id: M.score_lines([x for line in d.lines if (x := labelled(line))],
                                        [read(x) for x in by_doc[d.doc_id].lines]) for d in docs}

    labels = [(bench.normalise[f], d.truth.get(f)) for d in docs for f in bench.fields]
    unusable = sum(label is not None and normalise(label) is None for normalise, label in labels)
    unusable += sum(norm(c, label) is None for d in docs for line in d.lines for c, label in line.items())

    return Scored(
        bills=[d.doc_id for d in docs],
        cells={s: [c for d in docs for c in M.score_benchmark(d.doc_id, {f: d.truth.get(f) for f in bench.fields},
                                                              bench.normalise, r[d.doc_id])] for s, r in results.items()},
        lines={s: line_scores(r) for s, r in results.items()} if bench.has_lines else {},
        results=results, reader=_reader(results), unusable_labels=unusable)


def _reader(results: dict[str, dict[str, BillResult]]) -> str:
    """The OCR engine, as its records name it."""
    names = {r.model_id for r in results["ocr_rules"].values() if not M.has_failed(r)}
    return ", ".join(sorted(names))


# --- Numbers ------------------------------------------------------------------------------


def _scoped(scored: Scored, system: str) -> dict:
    cells = scored.cells[system]
    return {scope: M.trust(cells, scored.bills, inside) for scope, inside in M.SCOPES.items()}


def _by_field(scored: Scored, system: str) -> dict:
    out = {}
    for name in FIELD_NAMES:
        cells = [c for c in scored.cells[system] if c.field == name]
        if cells:
            r = M.reading(cells, scored.bills)
            t = M.trust(cells, scored.bills)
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
    results = scored.results[system]
    out = {
        "failed_documents": sum(M.has_failed(results[b]) for b in scored.bills),
        "reading": M.reading(scored.cells[system], scored.bills),
        "trust": _scoped(scored, system),
        "by_field": _by_field(scored, system),
        "risk_coverage": _curves(scored, system),
    }
    if scored.lines:
        out["lines"] = M.summarise_lines([scored.lines[system][b] for b in scored.bills])
    if scored.entries:
        out["bills"] = M.bill_level(scored.cells[system], scored.lines[system], [results[b] for b in scored.bills])
        out["problems"] = M.problem_cases(scored.entries, results)
        out["obscured"] = M.obscured_fields(scored.cells[system])
    return out


GROUPS: dict[str, Callable[[ManifestEntry], str]] = {
    "degradation": lambda e: e.degradation,
    "layout": lambda e: e.layout,
    "layout_seen": lambda e: "held out" if e.held_out_layout else "seen in development",
}


def breakdown(scored: Scored, key: Callable[[ManifestEntry], str]) -> dict:
    out = {}
    for group in sorted({key(e) for e in scored.entries}):
        bills = [e.doc_id for e in scored.entries if key(e) == group]
        inside = set(bills)
        out[group] = {"bills": len(bills), "systems": {}}
        for system in SYSTEMS:
            cells = [c for c in scored.cells[system] if c.doc_id in inside]
            t = _trust_pair(cells, bills)
            out[group]["systems"][system] = {"present_accuracy": M.reading(cells, bills)["present_accuracy"]} | t
    return out


def _trust_pair(cells, bills) -> dict:
    return {"coverage": M.trust(cells, bills, M.present)["coverage"], "silent_error": M.trust(cells, bills)["silent_error"]}


def _speed(paths: Paths, model_id: str, scored: Scored, corpus: str) -> dict:
    out = {}
    for name, reader in (("patram", model_id), ("ocr", scored.reader)):
        path = paths.extractions(reader, corpus)
        if reader and path.exists():
            out[name] = M.speed(list(read_extractions(path).values()))
    return out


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
                "bills": len(s.bills), "bills_without_records": s.unread, "ocr_engine": s.reader,
                "systems": {x: system_summary(s, x) for x in SYSTEMS},
                "breakdown": {g: breakdown(s, key) for g, key in GROUPS.items()},
                "speed": _speed(paths, model_id, s, corpus)}
            continue
        bench = benchmarks[name]
        try:
            s = scored[name] = score_bench(paths, model_id, bench)
        except (FileNotFoundError, ValueError) as exc:
            summary["not_scored"][name] = str(exc)
            continue
        summary["benchmarks"][name] = {
            "documents": len(s.bills), "licence": bench.licence, "source": bench.source, "note": bench.note,
            "unusable_labels": s.unusable_labels, "ocr_engine": s.reader,
            "systems": {x: system_summary(s, x) for x in SYSTEMS}, "speed": _speed(paths, model_id, s, corpus)}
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
        notes = list(self.notes)
        cells = [c for row in self.rows for c in row if isinstance(c, M.Estimate)]
        if any(c.low is not None for c in cells):
            notes.append(CI_NOTE)
        if any(c.exact_limit for c in cells):
            notes.append(EXACT_NOTE)
        return "\n".join(lines + ["", *notes]).rstrip() + "\n"

    def data(self) -> dict:
        return {"title": self.title, "columns": self.columns, "rows": self.rows, "notes": self.notes}


def show(cell) -> str:
    if cell is None:
        return "n/a"
    if isinstance(cell, M.Estimate):
        if cell.value is None:
            return "n/a"
        mark = "†" if cell.exact_limit else ""
        return f"{cell.value:.1%} [{100 * cell.low:.1f}, {100 * cell.high:.1f}]{mark}"
    return f"{cell:.1f}" if isinstance(cell, float) else str(cell).replace("|", "\\|").replace("\n", " ")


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


def failure_note(systems: dict) -> list[str]:
    failed = [f"{SHORT[s]} {x['failed_documents']}" for s, x in systems.items() if x["failed_documents"]]
    return [f"Documents that could not be processed, scored as misses: {', '.join(failed)}."] if failed else []


def headline(target: dict) -> Table:
    rows = []
    for s, x in target["systems"].items():
        rows.append([LABELS[s], x["reading"]["present_accuracy"], x["reading"]["bills_all_critical_correct"],
                     x["lines"]["exact_f1"], by_design(s, x["trust"]["present"]["coverage"]),
                     x["trust"]["present"]["accepted_accuracy"], x["trust"]["all"]["silent_error"],
                     by_design(s, x["problems"]["caught"]), by_design(s, x["problems"]["clean_with_problem_reason"])])
    return Table("headline", f"Headline results on {target['bills']} synthetic bills", [
        "System", "Fields read correctly (present)", "Bills with every critical field correct", "Exact line items (F1)",
        "Fields accepted (present)", "Accuracy among accepted (present)", "Silent errors (all fields)",
        "Planted problems caught", "Clean bills given a false problem"], rows,
        ["Accept-all systems have no checks: they catch nothing and raise no false alarm by design. OCR engine: "
         f"{target['ocr_engine']}.", *failure_note(target["systems"])])


def fields_table(target: dict) -> Table:
    systems = target["systems"]
    rows = []
    for f in systems["bahi"]["by_field"]:
        get = [systems[s]["by_field"][f] for s in SYSTEMS]
        rows.append([f, get[0]["present_accuracy"].den, *(g["present_accuracy"] for g in get),
                     get[0]["absent_correct_blank"].den, *(counted(g["absent_correct_blank"]) for g in get)])
    return Table("fields", "Reading accuracy by field", [
        "Field", "n present", *(SHORT[s] for s in SYSTEMS), "n absent",
        *(f"Correct blank: {SHORT[s]}" for s in SYSTEMS)], rows,
        ["Accuracy is on fields printed and legible. Correct blanks are counted apart, on fields the page does not carry."])


def trust_table(name: str, title: str, systems: dict, notes: Sequence[str] = ()) -> Table:
    rows = []
    for s, x in systems.items():
        for scope, t in x["trust"].items():
            if scope == "all" and t["coverage"].den == x["trust"]["present"]["coverage"].den:
                continue          # benchmarks label only what is printed, so both rows would be the same
            rows.append([LABELS[s], scope, t["coverage"].den, by_design(s, t["coverage"]), t["accepted_accuracy"],
                         t["silent_error"], counted(t["silent_wrong_value"]), counted(t["silent_blank"]),
                         by_design(s, t["review"]), by_design(s, t["abstain"])])
    return Table(name, title, [
        "System", "Fields", "n", "Accepted", "Accuracy among accepted", "Silent errors", "of which wrong value",
        "of which accepted blank", "Sent to review", "Abstained"], rows,
        ["Silent error: accepted and wrong, over all fields in scope. \"all\" adds absent and obscured fields.",
         *notes])


def bills_table(target: dict) -> Table:
    return Table("bills", "Whole bills", [
        "System", "Bills", "Need no person", "Untouched bills with a wrong header field",
        "Untouched bills with any error, lines included"],
        [[LABELS[s], target["bills"], by_design(s, x["bills"]["no_person_needed"]), counted(x["bills"]["untouched_with_field_error"]),
          counted(x["bills"]["untouched_with_any_error"])] for s, x in target["systems"].items()],
        ["A bill needs no person when every field, the line items and the bill as a whole are accepted."])


def lines_table(name: str, title: str, systems: dict) -> Table:
    columns = [c for c in LINE_FIELDS if systems["bahi"]["lines"]["columns"][c].den
               or any(x["lines"]["columns"][c].den for x in systems.values())]
    rows = [[LABELS[s], x["lines"]["precision"], x["lines"]["recall"], x["lines"]["f1"], x["lines"]["exact_f1"],
             *(x["lines"]["columns"][c] for c in columns)] for s, x in systems.items()]
    return Table(name, title, ["System", "Lines found: precision", "recall", "F1", "Exact lines F1", *columns], rows, [
        "Lines are matched one to one, first by equal taxable amount (most similar description first), then by "
        f"description similarity of at least {M.MIN_SIMILARITY}. Column accuracy is on matched lines. "
        "An exact line has every column right."])


def problems_table(target: dict) -> Table:
    systems = target["systems"]
    rows = [[case, x["n"], *(f"{systems[s]['problems']['by_case'][case]['caught']} "
                            f"({systems[s]['problems']['by_case'][case]['named']})" for s in SYSTEMS)]
            for case, x in systems["bahi"]["problems"]["by_case"].items()]
    first = systems["bahi"]["problems"]
    rows.append(["All planted problems", first["caught"].den, *(by_design(s, systems[s]["problems"]["caught"]) for s in SYSTEMS)])
    rows.append(["Clean bills given a document-problem reason", first["clean_with_problem_reason"].den,
                 *(by_design(s, systems[s]["problems"]["clean_with_problem_reason"]) for s in SYSTEMS)])
    rows.append(["Clean bills sent to a person", first["clean_sent_to_person"].den,
                 *(by_design(s, systems[s]["problems"]["clean_sent_to_person"]) for s in SYSTEMS)])
    rows.append(["Obscured fields held back", systems["bahi"]["obscured"]["n"],
                 *(systems[s]["obscured"]["held_back"] for s in SYSTEMS)])
    rows.append(["Obscured fields accepted with a wrong value", systems["bahi"]["obscured"]["n"],
                 *(systems[s]["obscured"]["accepted_wrong"] for s in SYSTEMS)])
    return Table("problems", "Planted problems and false alarms", ["Case", "n", *(SHORT[s] for s in SYSTEMS)], rows, [
        "Caught: an expected reason is on the bill, or every field that should be flagged was held back. In brackets: "
        "caught with the reason that names the problem. A system that holds everything back catches everything, so read "
        "this beside the clean-bill rows."])


def breakdown_table(target: dict) -> Table:
    rows = []
    for kind, groups in target["breakdown"].items():
        for group, x in groups.items():
            b = x["systems"]
            rows.append([kind, group, x["bills"], *(b[s]["present_accuracy"] for s in SYSTEMS),
                         b["bahi"]["coverage"], counted(b["bahi"]["silent_error"])])
    return Table("breakdowns", "By damage, layout, and seen against held-out layouts", [
        "Split by", "Group", "Bills", *(f"Read correctly: {SHORT[s]}" for s in SYSTEMS),
        "Bahi: accepted (present)", "Bahi: silent errors (all fields)"], rows)


def benchmark_table(name: str, bench: dict) -> Table:
    fields = list(bench["systems"]["bahi"]["by_field"])
    rows = [[LABELS[s], x["reading"]["present_accuracy"], *(x["by_field"][f]["present_accuracy"] for f in fields)]
            for s, x in bench["systems"].items()]
    counts = ", ".join(f"{f} {bench['systems']['bahi']['by_field'][f]['present_accuracy'].den}" for f in fields)
    unusable = bench["unusable_labels"]
    skipped = f" {unusable} labels that the benchmark's own normaliser cannot read are left out too." if unusable else ""
    return Table(f"benchmark_{name}", f"{name.upper()}: reading accuracy on {bench['documents']} documents",
                 ["System", "All fields", *fields], rows,
                 [f"Labelled values: {counts}. Fields without a label are not scored.{skipped}",
                  f"Source: {bench['source']} ({bench['licence']}). {bench['note']}".strip(),
                  f"OCR engine: {bench['ocr_engine']}.", *failure_note(bench["systems"])])


def speed_table(summary: dict) -> Table | None:
    parts = {summary["split"]: summary["target"]} if summary["target"] else {}
    parts |= summary["benchmarks"]
    rows = [[corpus, reader, step, x["bills"], x["median_s"], x["p95_s"]]
            for corpus, part in parts.items() for reader, steps in part["speed"].items() for step, x in steps.items()]
    return Table("speed", "Seconds per document, as recorded when each call was made", [
        "Documents", "Reader", "Pass", "n", "Median s", "95th percentile s"], rows, [
        "Model time only, one request at a time, model already loaded. \"bill\" is all passes together. The hardware is "
        "the machine that made the recording; see results/perf."]) if rows else None


def comparison_table(first: str, second: str, x: dict) -> Table:
    rows = [[label, x["first"][k], x["second"][k],
             f"{100 * d.value:+.1f} points [{100 * d.low:+.1f}, {100 * d.high:+.1f}]" if d.value is not None else "n/a",
             "no difference shown: the interval includes zero" if d.includes_zero else "the interval excludes zero"]
            for k, label in (("reading_accuracy", "Fields read correctly (present)"),
                             ("coverage", "Fields accepted (present)"), ("silent_error", "Silent errors (all fields)"))
            for d in [x["difference"][k]]]
    notes = [f"Same {x['bills']} bills, paired bootstrap over bills. Difference is {first} minus {second}.",
             f"{x['values_differ']} of {x['values']} field values differ; line items differ on {x['bills_with_different_lines']} bills."]
    if x["unpaired"]:
        notes.append(f"Left out because only one model read them: {', '.join(x['unpaired'])}.")
    return Table(f"compare_{first}_vs_{second}", f"{first} against {second}", [
        "Measure", first, second, "Difference", "Reading"], rows, notes)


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
            "degradation": entry.degradation, "layout": entry.layout})
    return rows


def failures_markdown(rows: list[dict]) -> str:
    silent = sum(r["status"] == "accept" for r in rows)
    out = ["### Every field Bahi got wrong or missed", "",
           f"{len(rows)} fields, of which {silent} were accepted (silent errors) and {len(rows) - silent} were held for a "
           "person. Causes are computed from what each pass answered. Accepted ones come first.", ""]
    causes = sorted({r["cause"] for r in rows}, key=lambda c: (-sum(r["cause"] == c for r in rows), c))
    columns = ["doc_id", "field", "truth", "value", "status", "reasons", "degradation", "layout"]
    for cause in causes:
        group = sorted((r for r in rows if r["cause"] == cause), key=lambda r: r["status"] != "accept")
        out += [f"#### {cause} ({len(group)})", "", "| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
        out += ["| " + " | ".join(show(", ".join(r[c]) if c == "reasons" else "(blank)" if r[c] is None else r[c])
                                 for c in columns) + " |" for r in group]
        out.append("")
    return "\n".join(out).rstrip() + "\n"


# --- Everything ---------------------------------------------------------------------------------


def render(summary: dict) -> list[Table]:
    out = []
    if target := summary["target"]:
        out += [headline(target), fields_table(target),
                trust_table("trust", "What was accepted, and how often that was wrong", target["systems"]),
                bills_table(target), lines_table("lines", "Line items", target["systems"]),
                problems_table(target), breakdown_table(target)]
    for name, bench in summary["benchmarks"].items():
        out.append(benchmark_table(name, bench))
        out.append(trust_table(f"benchmark_{name}_trust", f"{name.upper()}: what was accepted", bench["systems"], [
            "The checks assume Indian number formats and GST rules, so a correctly read foreign amount can be held back.",
            bench["note"]]))
        if "lines" in bench["systems"]["bahi"]:
            out.append(lines_table(f"benchmark_{name}_lines", f"{name.upper()}: line items", bench["systems"]))
    if speed := speed_table(summary):
        out.append(speed)
    out += [comparison_table(summary["model_id"], other, x) for other, x in summary.get("comparisons", {}).items()]
    return out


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
        write_text(folder / "risk_coverage.json", json.dumps(plain(
            {s: x["risk_coverage"] for s, x in summary["target"]["systems"].items()}), indent=1) + "\n")
    write_text(folder / "summary.json", json.dumps(plain(summary), ensure_ascii=False, indent=1) + "\n")
    return tables
