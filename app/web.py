"""The local web app: a JSON API and one static page. Everything is served from
this laptop; the page is allowed to load nothing from anywhere else."""

from __future__ import annotations

from flask import Flask, abort, jsonify, request, send_file

from bahi.schemas import FIELDS, LINE_FIELDS, Reason, Status

from . import export
from .review import PROBLEMS, SOFT, effective, indian, problem_fields, sentence
from .store import Batch, Library
from .worker import Worker

PORT = 5077
MAX_UPLOAD = 500 * 1024 * 1024


def _field_view(name, result, eff, decisions, readings) -> dict:
    field, spec = result.fields[name], FIELDS[name]
    # A problem with the bill is explained once, at the top.
    # Which readings differ says it all; "read only once" or "not sure" beside it would only confuse.
    less = {Reason.SINGLE_READ, Reason.LOW_CONFIDENCE} if Reason.PASSES_DISAGREE in field.reasons else set()
    reasons = [sentence(r, name, eff.values, readings) for r in field.reasons if r not in PROBLEMS and r not in less]
    if not reasons and field.reasons:
        reasons = ["See the warning above."]
    if name in eff.flagged and field.status == Status.ACCEPT:
        reasons = ["No total was found on this bill, so its amounts may have been missed. Look for this one on the page."]
    d = decisions.get(f"field:{name}")
    return {"name": name, "label": spec.label, "amount": spec.kind == "amount", "text": eff.texts[name],
            "status": field.status, "open": name in eff.open_fields, "flagged": name in eff.flagged,
            "decision": d and d["action"], "reasons": reasons}


def _problem_view(reason, result, eff, decisions, readings) -> dict:
    d = decisions.get(f"problem:{reason}")
    return {"reason": reason, "text": sentence(reason, None, eff.values, readings),
            "fields": problem_fields(result, reason), "open": reason in eff.open_problems,
            "decision": d and d["action"]}


def _line_view(item) -> dict:
    row = {k: item.raw.get(k) or getattr(item, k) or "" for k in LINE_FIELDS}
    if item.taxable_amount is not None:
        row["taxable_amount"] = indian(item.taxable_amount)
    return row


def bill_view(batch: Batch, bill_id: str) -> dict:
    bill = batch.bill(bill_id) or abort(404)
    view = {"id": bill_id, "filename": bill["filename"], "pages": len(batch.pages(bill_id)), "read": False}
    results = batch.results()
    if bill_id not in results:
        return view
    result, decisions = results[bill_id], batch.decisions().get(bill_id, {})
    readings = batch.readings().get(bill_id, {})
    eff = effective(result, decisions)
    twins = export.duplicates(batch, export.effective_bills(batch))
    return view | {
        "read": True, "status": eff.status, "outstanding": eff.outstanding, "seconds": result.seconds,
        "errors": result.errors, "failed": bool(result.errors) and not result.model_id, "left_out": eff.left_out, "duplicate_of": twins.get(bill_id, []),
        "problems": [_problem_view(r, result, eff, decisions, readings) for r in eff.problems],
        "fields": [_field_view(n, result, eff, decisions, readings) for n in result.fields],
        "lines": [_line_view(i) for i in eff.lines],
        "lines_flagged": result.lines_status != Status.ACCEPT, "lines_open": eff.lines_open,
        "lines_reasons": [sentence(r, None, eff.values, readings) for r in result.lines_reasons],
        "bill_open": eff.bill_open,
        "notes": [sentence(r, None, eff.values, readings) for r in result.bill_reasons if r in SOFT],
    }


def batch_view(batch: Batch, worker: Worker) -> dict:
    bills = export.effective_bills(batch)
    twins = export.duplicates(batch, bills)
    current = worker.reading()
    rows = []
    for bill in batch.bills:
        row = {"id": bill["id"], "filename": bill["filename"], "state": "waiting"}
        busy = current and current[:2] == (batch.id, bill["id"])
        if busy:
            row |= {"state": "reading", "seconds": round(current[2])}
        elif bill["id"] in bills and not worker.queued(batch.id, bill["id"]):
            result, eff = bills[bill["id"]]
            row |= {"state": "read", "status": eff.status, "outstanding": eff.outstanding, "seconds": result.seconds,
                    "supplier": eff.texts.get("supplier_name", ""), "total": eff.texts.get("invoice_total", ""),
                    "failed": bool(result.errors) and not result.model_id, "duplicate": bill["id"] in twins}
        rows.append(row)
    return {"id": batch.id, "name": batch.name, "bills": rows, "server_down": worker.down,
            "other_batch_reading": bool(current) and current[0] != batch.id}


def _checked_decision(batch: Batch, bill_id: str, body: dict) -> dict:
    """Reject anything that is not a decision this bill can take."""
    if bill_id not in batch.results():
        abort(404)
    target, action, value = str(body.get("target")), body.get("action"), body.get("value")
    kind, _, name = target.partition(":")
    allowed = {"field": {"confirm", "set", "absent", "undo"}, "problem": {"as_printed", "undo"},
               "lines": {"confirm", "set", "undo"}, "bill": {"confirm", "undo"}, "out": {"confirm", "undo"}}
    if action not in allowed.get(kind, ()) or (kind == "field" and name not in FIELDS):
        abort(400, "That is not a decision this bill can take.")
    if kind == "field" and action == "confirm":
        result = batch.results()[bill_id]
        if result.fields[name].status == Status.ABSTAIN:
            abort(400, "There is no value to confirm. Type it, or choose Not on the bill.")
    if kind == "field" and action == "set":
        value = str(value or "").strip()[:300]
        if FIELDS[name].normalise(value) is None:
            abort(400, f"{value or 'An empty box'} is not a valid {FIELDS[name].label.lower()}.")
    if kind == "lines" and action == "set":
        if not isinstance(value, list) or len(value) > 500 or not all(isinstance(r, dict) for r in value):
            abort(400, "Line items must be a list of rows.")
        value = [{k: str(row.get(k) or "").strip()[:300] for k in LINE_FIELDS} for row in value]
        value = [row for row in value if any(row.values())]
        for number, row in enumerate(value, 1):
            for k, text in row.items():
                if text and LINE_FIELDS[k](text) is None:
                    abort(400, f"Line {number}: {text} is not a valid {k.replace('_', ' ')}.")
    by = str(body.get("by") or "").strip()[:60] or "reviewer"
    return {"bill": bill_id, "target": target, "action": action, "by": by} | (
        {"value": value} if action == "set" else {})


def create_app(library: Library, worker: Worker, demo: bool = False) -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD
    app.config["MAX_FORM_PARTS"] = 2000

    @app.before_request
    def only_this_machine():
        if request.host.rsplit(":", 1)[0] not in ("127.0.0.1", "localhost"):
            abort(403)
        # Another web page cannot set this header, so it cannot post to this app.
        if request.method == "POST" and request.headers.get("X-Bahi") != "1":
            abort(403)

    @app.after_request
    def headers(response):
        response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(400)
    @app.errorhandler(413)
    def explain(error):
        return jsonify(error=error.description), error.code

    def get(batch_id: str) -> Batch:
        return library.get(batch_id) or abort(404)

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/batches")
    def batches():
        listed = [{"id": b.id, "name": b.name, "bills": len(b.bills), "created": b.meta["created"]}
                  for b in library.all()]
        return jsonify(batches=listed, demo=demo)

    @app.post("/api/batches")
    def upload():
        name = request.form.get("name", "").strip()[:80]
        if not name:
            abort(400, "Give the batch a name, such as the client and month.")
        files = [(f.filename or "", f.read()) for f in request.files.getlist("files")]
        try:
            batch, skipped = library.create(name, files)
        except ValueError as exc:
            abort(400, str(exc))
        worker.add(batch)
        return jsonify(id=batch.id, skipped=skipped)

    @app.get("/api/batches/<batch_id>")
    def batch(batch_id):
        return jsonify(batch_view(get(batch_id), worker))

    @app.get("/api/batches/<batch_id>/bills/<bill_id>")
    def bill(batch_id, bill_id):
        return jsonify(bill_view(get(batch_id), bill_id))

    @app.get("/api/batches/<batch_id>/bills/<bill_id>/pages/<int:number>")
    def page(batch_id, bill_id, number):
        b = get(batch_id)
        pages = b.pages(bill_id) if b.bill(bill_id) else []
        if not 1 <= number <= len(pages):
            abort(404)
        return send_file(pages[number - 1].resolve())

    @app.post("/api/batches/<batch_id>/bills/<bill_id>/decide")
    def decide(batch_id, bill_id):
        b = get(batch_id)
        b.add_decision(_checked_decision(b, bill_id, request.get_json()))
        return jsonify(bill_view(b, bill_id))

    @app.post("/api/batches/<batch_id>/bills/<bill_id>/reread")
    def reread(batch_id, bill_id):
        b = get(batch_id)
        result = b.results().get(bill_id) or abort(404)
        if not (result.errors and not result.model_id):
            abort(400, "Only a bill that could not be read can be read again.")
        worker.again(b, b.bill(bill_id))
        return jsonify(ok=True)

    @app.post("/api/resume")
    def resume():
        worker.resume()
        return jsonify(ok=True)

    @app.get("/api/batches/<batch_id>/export")
    def export_summary(batch_id):
        register, lines, summary = export.tables(get(batch_id))
        return jsonify(header=export.BILL_HEADER, rows=register, line_count=len(lines), summary=summary)

    @app.get("/api/batches/<batch_id>/export/<which>")
    def download(batch_id, which):
        paths, _ = export.write(get(batch_id))
        if which not in paths:
            abort(404)
        return send_file(paths[which].resolve(), as_attachment=True, download_name=f"{batch_id}-{paths[which].name}")

    return app
