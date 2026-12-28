"""Fill every number in README.md and docs/writeup.md from the files the scripts wrote.

    uv run python -m docs.fill            write the documents
    uv run python -m docs.fill --check    exit 1 if a document is not up to date

Two kinds of marker. Nothing else in a document is touched.

A table, copied from a generated Markdown table (title dropped, notes kept):

    <!-- table: headline cols="System,Silent errors (header fields)" rows="bahi" notes="no" -->
    <!-- /table -->

``headline`` is results/tables/headline.md, ``<folder>/headline`` a table of another run.
``cols`` and ``rows`` take labels or short forms of them, separated by ";" if there is
one in the text, else by ",". ``rows`` matches the first column.

One number, written between <!--n: WHAT--> and <!--/n-->. WHAT is one of

    headline/bahi/fields_accepted            table / row / column, from the table's JSON twin
    benchmark_cord_trust/bahi:printed_fields/accepted     rows named by their first two columns
    summary#benchmarks/cord/documents        a path in the tables folder's summary.json
    perf/cost.json#measured/model_id=NAME/total_inr       a path in a file under results/

optionally followed by fmt=full|num|den|low|high|gb or a Python format such as fmt=.2f.

A missing file, key or label is an error that names the marker. Nothing is written
unless --partial is given, which writes TBD for what is missing. A document is only
written from test-set tables of a frozen run; --stdout prints from any folder.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from bahi.eval.runner import SETS

REPO = Path(__file__).resolve().parents[1]
DOCUMENTS = ("README.md", "docs/writeup.md")
MISSING = "TBD"
UNPUBLISHABLE = ("NOT THE PUBLISHED RESULT", "THRESHOLDS NOT FITTED", "WARNING")

TABLE = re.compile(r"(<!-- table: (?P<name>\S+)(?P<args>[^\n]*?)-->)(?P<body>.*?)(<!-- /table -->)", re.DOTALL)
NUMBER = re.compile(r"(<!--n: (?P<spec>[^\n]*?)-->)(?P<body>[^\n]*?)(<!--/n-->)")
ARGUMENT = re.compile(r'(\w+)="([^"]*)"')


class FillError(Exception):
    pass


def slug(label: str, short: bool = False) -> str:
    if short:
        label = re.sub(r"\([^)]*\)", "", label)
    return re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")


def pick(wanted: str, labels: list[str], what: str) -> list[int]:
    """Positions of the label: as written, else its slug, else its slug without brackets."""
    for match in (lambda x: x == wanted, lambda x: slug(x) == slug(wanted),
                  lambda x: slug(x, short=True) == slug(wanted)):
        if found := [i for i, x in enumerate(labels) if match(x)]:
            if len({labels[i] for i in found}) > 1:
                raise FillError(f"{what} {wanted!r} is ambiguous: {sorted({labels[i] for i in found})}")
            return found
    raise FillError(f"no {what} {wanted!r}; there is: {list(dict.fromkeys(labels))}")


def cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


class Sources:
    """The generated files, read once each."""

    def __init__(self, tables: Path, results: Path):
        self.tables, self.results = tables, results
        self.used: set[Path] = set()          # table folders that a document took something from

    def read(self, path: Path) -> str:
        if not path.is_file():
            raise FillError(f"there is no file {_shown(path)}")
        return path.read_text(encoding="utf-8")

    def json(self, path: Path):
        return json.loads(self.read(path))

    def table_path(self, name: str, suffix: str) -> Path:
        folder, _, stem = name.rpartition("/")
        base = self.tables / folder if folder else self.tables
        self.used.add(base)
        return base / f"{stem}{suffix}"

    def markdown(self, name: str) -> tuple[list[str], list[list[str]], list[str]]:
        lines = self.read(self.table_path(name, ".md")).splitlines()
        rows = [cells(x) for x in lines if x.startswith("|")]
        if len(rows) < 2:
            raise FillError(f"{name}.md holds no table")
        return rows[0], rows[2:], [x for x in lines if x.startswith("- ")]


def _shown(path: Path) -> str:
    return path.relative_to(REPO).as_posix() if path.is_relative_to(REPO) else str(path)


# --- Tables -----------------------------------------------------------------------------


def split_list(text: str) -> list[str]:
    return [x.strip() for x in text.split(";" if ";" in text else ",") if x.strip()]


def table_block(sources: Sources, name: str, args: str) -> str:
    options = dict(ARGUMENT.findall(args))
    if ARGUMENT.sub("", args).strip() or set(options) - {"cols", "rows", "notes"}:
        raise FillError(f"cannot read the options {args.strip()!r}; write cols=\"...\", rows=\"...\", notes=\"no\"")
    header, rows, notes = sources.markdown(name)
    if bad := [n for n in notes if any(w in n for w in UNPUBLISHABLE)]:
        raise FillError(f"the table says it must not be published: {bad[0][2:]}")
    columns = list(range(len(header)))
    if "cols" in options:
        columns = [pick(c, header, "column")[0] for c in split_list(options["cols"])]
    if "rows" in options:
        first = [r[0] for r in rows]
        rows = [rows[i] for wanted in split_list(options["rows"]) for i in pick(wanted, first, "row")]
    out = ["| " + " | ".join(header[i] for i in columns) + " |", "|" + "---|" * len(columns)]
    out += ["| " + " | ".join(r[i] for i in columns) + " |" for r in rows]
    if notes and options.get("notes") != "no":
        out += ["", *notes]
    return "\n" + "\n".join(out) + "\n"


# --- Single numbers -----------------------------------------------------------------------


def walk(value, path: str):
    for step in path.split("/"):
        if isinstance(value, list):
            key, equals, wanted = step.partition("=")
            if equals:
                found = [x for x in value if isinstance(x, dict) and str(x.get(key)) == wanted]
            else:
                found = value[int(step):][:1] if step.isdigit() else []
            if len(found) != 1:
                raise FillError(f"{step!r} names {len(found)} entries of a list")
            value = found[0]
        elif isinstance(value, dict) and step in value:
            value = value[step]
        else:
            there = sorted(value) if isinstance(value, dict) else type(value).__name__
            raise FillError(f"no key {step!r}; there is: {there}")
    return value


def table_cell(sources: Sources, spec: str, full: bool):
    parts = spec.rsplit("/", 2)
    if len(parts) != 3:
        raise FillError("write it as table/row/column")
    name, row, column = parts
    if full:
        header, rows, _ = sources.markdown(name)
    else:
        data = sources.json(sources.table_path(name, ".json"))
        header, rows = data["columns"], data["rows"]
    j = pick(column, header, "column")[0]
    keys = [str(r[0]) for r in rows]
    try:
        found = pick(row, keys, "row")
    except FillError:
        wanted = row.split(":")
        found = [i for i, r in enumerate(rows)
                 if len(wanted) > 1 and all(slug(str(c)) == slug(w) or slug(str(c), True) == slug(w)
                                            for c, w in zip(r, wanted))]
        if not found:
            raise
    if len(found) != 1:
        raise FillError(f"row {row!r} matches {len(found)} rows; add the second column as row:second")
    return rows[found[0]][j]


def render(value, fmt: str | None) -> str:
    """One cell or JSON value as text, in the same form as the generated tables."""
    if isinstance(value, dict) and "differing" in value:          # a paired difference, in points
        if fmt in ("low", "high"):
            value, fmt = value.get(fmt), None
        else:
            value = value.get("value")
        if value is None:
            raise FillError("this difference has no such number")
        return f"{100 * value:+.1f}"
    if isinstance(value, dict) and "den" in value:                # a rate over bills or fields
        if fmt in ("num", "den"):
            return str(value[fmt])
        wanted = fmt if fmt in ("low", "high") else "value"
        number = value.get(wanted)
        if number is None and wanted != "value":
            number = (value.get("few") or {}).get(wanted)
        if number is None:
            raise FillError(f"this rate has no {wanted}")
        num, den = value.get("num"), value["den"]
        if wanted == "value" and num is not None and den and abs(num / den - number) < 1e-4:
            number = num / den              # the stored value is rounded already; rounding it again can differ from the table
        return f"{number:.1%}"
    if value is None:
        raise FillError("the value is empty: it was not measured")
    if isinstance(value, (dict, list)):
        raise FillError("this is not a single value")
    if fmt == "gb":
        return f"{value / 1e9:.1f} GB"
    if fmt and fmt not in ("full", "num", "den", "low", "high"):
        return format(value, fmt)
    if fmt and fmt != "full":
        raise FillError(f"fmt={fmt} needs a rate")
    return f"{value:.1f}" if isinstance(value, float) else str(value)


def number(sources: Sources, spec: str) -> str:
    spec, _, fmt = spec.strip().partition(" fmt=")
    spec, fmt = spec.strip(), fmt.strip() or None
    if "#" in spec:
        file, _, path = spec.partition("#")
        if file == "summary" or file.endswith("/summary"):
            value = walk(sources.json(sources.table_path(file, ".json")), path)
        else:
            value = walk(sources.json(sources.results / file), path)
    else:
        value = table_cell(sources, spec, full=fmt == "full")
    text = render(value, fmt)
    if "|" in text.replace("\\|", ""):
        raise FillError("the value holds a | and would break a table")
    return text


# --- Documents -----------------------------------------------------------------------------


def fill(text: str, sources: Sources) -> tuple[str, list[str]]:
    """The filled document, with TBD where a marker could not be filled, and what went wrong."""
    errors: list[str] = []

    def table(m: re.Match) -> str:
        try:
            body = table_block(sources, m["name"], m["args"])
        except (FillError, ValueError) as exc:
            errors.append(f"table: {m['name']}: {exc}")
            body = f"\n{MISSING}\n"
        return m[1] + body + m[5]

    def inline(m: re.Match) -> str:
        try:
            body = number(sources, m["spec"])
        except (FillError, ValueError, TypeError, KeyError) as exc:
            errors.append(f"n: {m['spec']}: {exc}")
            body = MISSING
        return m[1] + body + m[4]

    text = NUMBER.sub(inline, TABLE.sub(table, text))
    opened = len(re.findall(r"<!-- table:", text)), len(re.findall(r"<!--n:", text))
    closed = len(TABLE.findall(text)), len(NUMBER.findall(text))
    if opened != closed:
        errors.append(f"a marker is not closed: {opened[0]} tables and {opened[1]} numbers opened, "
                      f"{closed[0]} and {closed[1]} matched")
    return text, errors


def not_publishable(sources: Sources) -> list[str]:
    """Why the tables that were used may not go into a document. A missing folder is not a reason:
    its markers have failed already."""
    out = []
    for folder in sorted(sources.used):
        path = folder / "summary.json"
        if not path.is_file():
            if folder.is_dir():
                out.append(f"{_shown(folder)} has no summary.json")
            continue
        summary = json.loads(path.read_text(encoding="utf-8"))
        if summary.get("split") not in SETS or SETS[summary["split"]].development:
            out.append(f"{_shown(folder)} holds {summary.get('split')} tables, not test tables")
        elif summary.get("freeze", {}).get("state") != "matches":
            out.append(f"{_shown(folder)} is not from a frozen run")
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m docs.fill", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("documents", nargs="*", type=Path, help="default: README.md and, if it exists, docs/writeup.md")
    p.add_argument("--tables", type=Path, default=REPO / "results" / "tables", help="folder of generated tables")
    p.add_argument("--results", type=Path, default=REPO / "results", help="folder that # paths start from")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="write nothing; exit 1 unless every document is up to date")
    mode.add_argument("--stdout", action="store_true", help="write nothing; print the filled documents")
    mode.add_argument("--partial", action="store_true", help="write what can be filled, TBD elsewhere; still exits 1")
    a = p.parse_args(argv)
    documents = a.documents or [REPO / d for d in DOCUMENTS if d == "README.md" or (REPO / d).exists()]

    sources = Sources(a.tables.resolve(), a.results.resolve())
    filled, errors = {}, []
    for path in documents:
        if not path.is_file():
            errors.append(f"{_shown(path)}: there is no such document")
            continue
        old = path.read_text(encoding="utf-8")
        new, found = fill(old, sources)
        filled[path] = old, new
        errors += [f"{_shown(path)}: {e}" for e in found]
    refused = [] if a.stdout else not_publishable(sources)

    for e in errors:
        print(f"ERROR {e}", file=sys.stderr)
    for why in refused:
        print(f"REFUSED: {why}", file=sys.stderr)
    if a.stdout:
        for old, new in filled.values():
            print(new, end="")
    elif a.check:
        stale = [p for p, (old, new) in filled.items() if old != new]
        for path in stale:
            print(f"OUT OF DATE: {_shown(path)}", file=sys.stderr)
        if stale or errors or refused:
            return 1
        print("Documents are up to date.")
    elif not refused and (a.partial or not errors):
        for path, (old, new) in filled.items():
            if old != new:
                path.write_text(new, encoding="utf-8")
            print(f"{'filled' if old != new else 'unchanged'}: {_shown(path)}")
    else:
        print("Nothing was written.", file=sys.stderr)
    return 1 if errors or refused else 0


if __name__ == "__main__":
    raise SystemExit(main())
