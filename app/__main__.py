"""uv run python -m app                                  the review screen
uv run python -m app process <folder> --out <batch>     read a folder of bills
uv run python -m app export <batch>                     write the purchase register
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import export
from .store import ACCEPTED_SUFFIXES, Batch, Library
from .stub import StubReader
from .web import PORT, create_app
from .worker import PatramReader, Worker

DEFAULT_DATA = "~/Bahi"    # outside the repository: these are clients' bills


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--endpoint", default="http://127.0.0.1:8077/v1", help="model server (default: %(default)s)")
    common.add_argument("--model-id", help="name of the weights, recorded in results")
    common.add_argument("--stub", action="store_true", help="demo mode: made-up readings, no model")
    common.add_argument("--data", default=DEFAULT_DATA, help="where batches and the call cache are kept (default: %(default)s)")
    parser = argparse.ArgumentParser(prog="python -m app", parents=[common])
    parser.add_argument("--port", type=int, default=PORT)
    commands = parser.add_subparsers(dest="command")
    process = commands.add_parser("process", help="read every bill in a folder", parents=[_suppressed(common)])
    process.add_argument("folder", type=Path)
    process.add_argument("--out", type=Path, required=True, help="batch folder; an unfinished one is resumed")
    exporting = commands.add_parser("export", help="write the CSV files for a batch")
    exporting.add_argument("batch", type=Path)
    return parser


def _suppressed(common: argparse.ArgumentParser) -> argparse.ArgumentParser:
    """The same options after the subcommand, without overwriting ones given before it."""
    again = argparse.ArgumentParser(add_help=False)
    for action in common._actions:
        kwargs = {"help": action.help.replace(" (default: %(default)s)", ""), "default": argparse.SUPPRESS}
        if action.nargs == 0:
            kwargs["action"] = "store_true"
        again.add_argument(*action.option_strings, **kwargs)
    return again


def _worker(args, delay: float) -> Worker:
    # The cache holds what was read off clients' bills, so it stays with the batches.
    cache = Path(args.data).expanduser() / ".callcache"
    return Worker(StubReader(delay) if args.stub else PatramReader(args.endpoint, args.model_id, cache))


def _process(args) -> int:
    if (args.out / "batch.json").exists():
        batch = Batch(args.out)
    else:
        if args.out.exists() and any(args.out.iterdir()):
            print(f"{args.out} is not empty and is not a batch.", file=sys.stderr)
            return 1
        files = [(p.name, p.read_bytes()) for p in sorted(args.folder.iterdir())
                 if p.is_file() and p.suffix.lower() in ACCEPTED_SUFFIXES]
        try:
            batch, _ = Batch.create(args.out, args.folder.resolve().name, files)
        except ValueError as exc:
            print(exc, file=sys.stderr)
            return 1
    worker = _worker(args, delay=0)
    worker.add(batch)
    names = {b["id"]: b["filename"] for b in batch.bills}
    seen = set(batch.results())
    while worker.step():
        for bill_id, eff in ((i, e) for i, (_, e) in export.effective_bills(batch).items() if i not in seen):
            seconds = batch.results()[bill_id].seconds
            need = f"{eff.outstanding} to check" if eff.outstanding else "nothing to check"
            print(f"{names[bill_id]}: {need}, {seconds:.1f} s", flush=True)
            seen.add(bill_id)
    if worker.down:
        print(worker.down, file=sys.stderr)
        return 2
    return 0


def _export(args) -> int:
    if not (args.batch / "batch.json").exists():
        print(f"{args.batch} is not a batch folder.", file=sys.stderr)
        return 1
    paths, summary = export.write(Batch(args.batch))
    for path in paths.values():
        print(path)
    for key, label in (("not_reviewed", "NOT REVIEWED"), ("not_read", "NOT READ YET"), ("left_out", "Left out"),
                       ("duplicates", "Possible duplicates")):
        if summary[key]:
            print(f"{label}: {', '.join(summary[key])}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "process":
        return _process(args)
    if args.command == "export":
        return _export(args)
    library = Library(args.data)
    worker = _worker(args, delay=1.5)
    for batch in reversed(library.all()):
        worker.add(batch)    # carry on with anything a previous run did not finish
    worker.start()
    print(f"Bahi is at http://127.0.0.1:{args.port}  (batches in {library.root})")
    create_app(library, worker, demo=args.stub).run(host="127.0.0.1", port=args.port, threaded=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
