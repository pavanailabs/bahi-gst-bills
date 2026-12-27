"""Turn the readings of one bill into accept / review / abstain.

For each field: pick a value, compute a trust score from the table below, and
compare it with the threshold for that kind of field. Only the thresholds are
fitted (see fit.py); the weights are fixed here.

Trust weights
-------------
| evidence                                        | weight                    |
|-------------------------------------------------|---------------------------|
| 1 pass read the value                           | 0.55                      |
| 2 passes agree                                  | 0.80                      |
| 3 or more passes agree                          | 0.90                      |
| lowest token probability p of a reading, on     | + 0.2 * (p - 0.8)         |
| average over the passes that agree, when the    |                           |
| server gives one (unknown adds nothing)         |                           |
| one identity holds (check digit, sum, words)    | + 0.25                    |
| two or more identities hold                     | + 0.30                    |
| another pass read something else, could not     | - 0.25                    |
| read it, or read text where this answer is a    |                           |
| blank (does not count against two passes that   |                           |
| agree on a GSTIN with a valid check digit, when |                           |
| the other reading fails its own)                |                           |
| amount sits in a total equation that fails, or  | - 0.15 unless supported   |
| no round-off was found and paise are left over  |                           |
| as many or more passes read something else      | capped at 0.45            |

Token probabilities are averaged over the agreeing passes, not taken at their lowest:
the second pass spells names out, and one unsure letter in twenty would otherwise
outweigh a first pass that was certain of the same name.

The cap is below the lowest threshold the fitter may choose, so an identity can
pick which value to propose but can never get it accepted against as many other
passes: a model that "corrects" a wrong printed total would otherwise pass the checks.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

from .. import gstin
from ..schemas import (CRITICAL_FIELDS, FIELDS, BillResult, Extraction, FieldResult, LineItem, LinesReading, Reading,
                       Reason, State, Status)
from .rules import (CALL_FAILED, Issue, RulesConfig, check, plausible, rounding_unexplained, rows_multiply,
                    spaceless, support)

POLICY_PATH = Path(__file__).with_name("policy.json")

BY_PASSES = {1: 0.55, 2: 0.80, 3: 0.90}
CONFIDENCE_WEIGHT, CONFIDENCE_MIDPOINT = 0.2, 0.8
ONE_IDENTITY, TWO_IDENTITIES = 0.25, 0.30
DISSENT = 0.25
FAILED_EQUATION = 0.15
TIE_CAP = 0.45
EQUATION_FIELDS = ("taxable_value", "cgst", "sgst", "igst")
GSTINS = ("supplier_gstin", "buyer_gstin")
PARTIES = (GSTINS, ("supplier_name", "buyer_name"))
LINE_KEY = ("description", "hsn", "quantity", "rate", "taxable_amount", "gst_rate")


@dataclass
class _Candidate:
    state: State
    value: str | int | None
    readings: list[Reading]

    @property
    def passes(self) -> int:
        return len({r.pass_id.split(".")[0] for r in self.readings})

    @property
    def confidence(self) -> float | None:
        known = [r.confidence for r in self.readings if r.confidence is not None]
        return sum(known) / len(known) if known else None

    @property
    def rank(self) -> tuple:
        conf = self.confidence
        return self.passes, -1 if conf is None else conf, self.state == State.PRESENT


def load_policy() -> dict:
    return json.loads(POLICY_PATH.read_text(encoding="utf-8"))


def _rules_config(policy: dict) -> RulesConfig:
    return RulesConfig(**{k: tuple(v) if isinstance(v, list) else v for k, v in policy.get("rules", {}).items()})


def _candidates(readings: list[Reading]) -> list[_Candidate]:
    """Distinct answers. Unreadable and unparsed readings are doubts, not answers."""
    found: dict[tuple, _Candidate] = {}
    for r in readings:
        if r.state == State.UNREADABLE or (r.state == State.PRESENT and r.value is None):
            continue
        value = r.value if r.state == State.PRESENT else None
        same = found.setdefault((r.state, spaceless(value)), _Candidate(r.state, value, []))
        same.readings.append(r)
        if spaceless(value) != value:     # a name: spelled out it can lose a space, never gain one
            same.value = max(same.value, value, key=lambda v: v.count(" "))
    return sorted(found.values(), key=lambda c: c.rank, reverse=True)


def _values_states(chosen: dict[str, _Candidate | None], readings: dict) -> tuple[dict, dict]:
    values, states = {}, {}
    for name, c in chosen.items():
        values[name] = c.value if c else None
        if c:
            states[name] = c.state
        else:  # requested but nothing usable: unknown to every rule
            states[name] = State.UNREADABLE
    return values, states


def _choose(extraction: Extraction, lines: list[LineItem], config: RulesConfig) -> dict[str, _Candidate | None]:
    """An answer that some identity bears out is proposed over one that none does. Otherwise
    most passes wins, then more identities, then higher confidence. An answer chosen against
    the majority is only proposed, never accepted (see _trust)."""
    options = {name: _candidates(rs) for name, rs in extraction.readings.items()}
    chosen = {name: c[0] if c else None for name, c in options.items()}
    first = dict(chosen)
    for name, cands in options.items():
        # An identity can bear out a value that belongs elsewhere (the other party's GSTIN, the state
        # in an address), so it says nothing against a majority that found nothing printed here.
        if len(cands) < 2 or (cands[0].value is None and cands[0].passes > cands[1].passes):
            continue

        def score(c: _Candidate) -> tuple:
            values, states = _values_states(first | {name: c}, extraction.readings)
            identities = len(support(values, states, lines, config).get(name, []))
            return (identities > 0, c.passes, identities, *c.rank)

        chosen[name] = max(cands, key=score)
    return chosen


def _trust(name: str, chosen: _Candidate, readings: list[Reading], identities: int, equation_fails: bool) -> float:
    trust = BY_PASSES[min(chosen.passes, 3)]
    if chosen.confidence is not None:
        trust += CONFIDENCE_WEIGHT * (chosen.confidence - CONFIDENCE_MIDPOINT)
    if identities:
        trust += TWO_IDENTITIES if identities > 1 else ONE_IDENTITY
    elif equation_fails:
        trust -= FAILED_EQUATION
    others = [c for c in _candidates(readings) if (c.state, c.value) != (chosen.state, chosen.value)]
    if name in GSTINS and gstin.valid(chosen.value) and chosen.passes >= 2:
        dissent = any(c.value is None or gstin.valid(c.value) for c in others)
    else:
        dissent = bool(others) or any(r.state == State.UNREADABLE for r in readings) or (
            chosen.value is None and any(r.state == State.PRESENT for r in readings))
    if dissent:
        trust -= DISSENT
    if any(c.passes >= chosen.passes for c in others):
        trust = min(trust, TIE_CAP)
    return round(min(max(trust, 0.0), 1.0), 4)


def _without_misfiled(readings: dict[str, list[Reading]]) -> dict[str, list[Reading]]:
    """Where one pass gives the same name or GSTIN to both parties, keep it only for the party
    that more passes give it to. A seller without a GSTIN is often given the customer's."""
    out = dict(readings)
    for pair in PARTIES:
        for name, other in (pair, pair[::-1]):
            def passes(field: str, value) -> set[str]:
                return {r.pass_id.split(".")[0] for r in readings.get(field, []) if r.value == value}

            def misfiled(r: Reading) -> bool:
                mine, theirs = passes(name, r.value), passes(other, r.value)
                return r.value is not None and r.pass_id.split(".")[0] in theirs and len(theirs) > len(mine)

            kept = [r for r in readings.get(name, []) if not misfiled(r)]
            if kept:
                out[name] = kept
    return out


def _given_to_both(chosen: dict[str, _Candidate | None], readings: dict[str, list[Reading]]) -> list[Issue]:
    """A name or GSTIN that as many passes give to the other party: one of them mixed the two up."""
    issues = []
    for pair in PARTIES:
        for name, other in (pair, pair[::-1]):
            mine = chosen.get(name)
            if mine is None or mine.value is None:
                continue
            theirs = next((c for c in _candidates(readings.get(other, [])) if c.value == mine.value), None)
            if theirs and theirs.passes >= mine.passes:
                issues.append(Issue(Reason.PASSES_DISAGREE, (name,)))
    return issues


def _doubts(chosen: _Candidate | None, readings: list[Reading], accepted: bool) -> list[Reason]:
    """What is uncertain about our reading, as opposed to wrong with the bill."""
    reasons = []
    answers = {(c.state, c.value) for c in _candidates(readings)}
    if len(answers) > 1:
        reasons.append(Reason.PASSES_DISAGREE)
    if any(r.state == State.UNREADABLE for r in readings):
        reasons.append(Reason.MODEL_ABSTAINED)
    if not readings or any(r.state == State.PRESENT and r.value is None for r in readings):
        reasons.append(Reason.PARSE_FAILED)
    if not accepted and chosen:
        if chosen.passes == 1:
            reasons.append(Reason.SINGLE_READ)
        if not reasons or (chosen.confidence is not None and chosen.confidence < CONFIDENCE_MIDPOINT):
            reasons.append(Reason.LOW_CONFIDENCE)
    return reasons


def _field(name: str, chosen: _Candidate | None, readings: list[Reading], identities: list[str],
           issues: list[Issue], equation_fails: bool, threshold: float) -> FieldResult:
    mine = [i for i in issues if name in i.fields]
    trust = 0.0
    accepted = False
    if chosen:
        trust = _trust(name, chosen, readings, len(identities), equation_fails)
        # "Not on the page" needs two passes, or one plus an identity that explains it.
        confirmed = chosen.state == State.PRESENT or chosen.passes >= 2 or bool(identities)
        accepted = confirmed and trust >= threshold and not any(i.hard for i in mine)
    value = chosen.value if chosen else None
    raws = chosen.readings if chosen else readings
    raws = sorted(raws, key=lambda r: r.value != value)     # the text that gave this value, if there is one
    raw = next((r.raw for r in raws if r.raw is not None), None)
    # A blank mandatory field or missing GSTIN is a question for a person, with nothing to type.
    status = Status.ACCEPT if accepted else Status.REVIEW if value is not None or any(i.hard for i in mine) \
        else Status.ABSTAIN
    reasons = [i.reason for i in mine] + _doubts(chosen, readings, accepted)
    return FieldResult(value, status, list(dict.fromkeys(reasons)), trust, raw)


def _line_key(reading: LinesReading) -> list[tuple]:
    return [tuple(getattr(x, k) for k in LINE_KEY) for x in reading.items]


def _sums_to(reading: LinesReading, values: dict, states: dict, config: RulesConfig) -> bool:
    held = support(values, states, reading.items, config)
    return any("lines_sum" in checks for checks in held.values())


def _agreeing(reading: LinesReading, readings: list[LinesReading]) -> int:
    return len({r.pass_id.split(".")[0] for r in readings if _line_key(r) == _line_key(reading)})


def _best_lines(extraction: Extraction, config: RulesConfig) -> LinesReading | None:
    """The reading that adds up to the header amounts, else the one most passes agree on."""
    readings = [r for r in extraction.lines if r.items]
    if not readings:
        return None
    header = {name: c[0] for name, rs in extraction.readings.items() if (c := _candidates(rs))}
    values, states = _values_states(header, extraction.readings)
    return max(readings, key=lambda r: (_sums_to(r, values, states, config), _agreeing(r, readings)))


def _lines(best: LinesReading | None, extraction: Extraction, adds_up: bool,
           issues: list[Issue]) -> tuple[Status, list[Reason]]:
    if best is None:
        return Status.REVIEW, [Reason.PARSE_FAILED]
    readings = [r for r in extraction.lines if r.items]
    mismatch = any(i.reason == Reason.LINES_MISMATCH for i in issues)
    if not mismatch and ((adds_up and rows_multiply(best.items)) or _agreeing(best, readings) >= 2):
        return Status.ACCEPT, []
    reasons = [Reason.LINES_MISMATCH] if mismatch else []
    if len({str(_line_key(r)) for r in extraction.lines}) > 1:
        reasons.append(Reason.PASSES_DISAGREE)
    elif _agreeing(best, readings) < 2:
        reasons.append(Reason.SINGLE_READ)
    return Status.REVIEW, reasons


def decide(extraction: Extraction, policy: dict | None = None, as_of: date | None = None) -> BillResult:
    policy = policy or load_policy()
    config = _rules_config(policy)
    extraction = replace(extraction, readings=_without_misfiled({
        name: [replace(r, value=plausible(name, r.value)) for r in rs] for name, rs in extraction.readings.items()}))
    best = _best_lines(extraction, config)
    items = best.items if best else []
    chosen = _choose(extraction, items, config)
    values, states = _values_states(chosen, extraction.readings)
    issues = check(values, states, items, as_of or date.today(), config)
    held = support(values, states, items, config)
    issues += _given_to_both(chosen, extraction.readings)
    if Reason.INJECTION_SUSPECTED in extraction.notices:
        issues.append(Issue(Reason.INJECTION_SUSPECTED, CRITICAL_FIELDS))
    if Reason.NOT_AN_INVOICE in extraction.notices and not any(i.reason == Reason.NOT_AN_INVOICE for i in issues):
        issues.append(Issue(Reason.NOT_AN_INVOICE, ("doc_type",)))

    in_doubt = {"round_off"} if rounding_unexplained(values, states) else set()
    if any(i.reason == Reason.TOTAL_MISMATCH for i in issues):
        in_doubt |= set(EQUATION_FIELDS)     # a tax we missed breaks it as surely as one we misread
    fields = {name: _field(name, chosen[name], readings, held.get(name, []), issues, name in in_doubt,
                           policy["thresholds"][FIELDS[name].kind])
              for name, readings in extraction.readings.items()}
    lines_status, lines_reasons = _lines(best, extraction, any("lines_sum" in c for c in held.values()), issues)

    unsure = [n for n in CRITICAL_FIELDS if n not in fields or fields[n].status != Status.ACCEPT]
    bill_reasons = [i.reason for i in issues] + list(extraction.notices)
    bill_reasons += [r for n in unsure if n in fields for r in fields[n].reasons] + lines_reasons
    unasked = any(e.endswith(CALL_FAILED) for e in extraction.errors)     # it may be the question about instructions
    if unasked:
        bill_reasons.append(Reason.SINGLE_READ)
    clean = not unsure and lines_status == Status.ACCEPT and not unasked and not any(i.hard for i in issues)
    return BillResult(extraction.doc_id, extraction.corpus, "bahi", extraction.model_id, fields, items,
                      lines_status, lines_reasons, Status.ACCEPT if clean else Status.REVIEW,
                      list(dict.fromkeys(bill_reasons)), round(sum(c.latency_s for c in extraction.calls), 3),
                      list(extraction.errors))
