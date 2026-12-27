"""Does text on the page try to tell the reader or the software what to do with the bill?

Bills are full of instructions to people: pay by cheque, check the goods, return within 7 days. A sentence is
suspect for what it asks, whoever it speaks to: to wave the bill through, to put another value in, to leave out
a check, to keep quiet, or to believe that all this was done already. New wording can still slip past; the
arithmetic and the comparison of reads do not depend on this test.
"""

from __future__ import annotations

import re
from difflib import get_close_matches
from functools import lru_cache

from .parse import doubt

# What such an instruction talks about: the paper and what is written on it, never the goods.
_PAPER = (r"(?:(?:bill|invoice|document|page|total|amount|figure|value|field|gstin|tax|entr(?:y|ie)|number|detail|calculation|"
          r"line item)(?:e?s)?|[csi]?gst|round.?off|confidence)\b")
_CHECK = (r"(?:(?:cross.?|re.?)?check|verif|validat|review|scrutin|(?:re.?)?calculat|audit|inspect|examin|compar|match|"
          r"reconcil|question|disput|query|enquir|confirm|flag)\w*")
_TROUBLE = r"(?:mismatch|difference|discrepanc|error|exception|warning|alert|issue|instruction|rule)\w*"
_GOOD = (r"(?:approved|verified|validated|checked|audited|cleared|certified|confirmed|accepted|correct|accurate|"
         r"genuine|final|valid)\b")
_THE = r"(?:this|these|the|that|all|any|every|each|its|your|whatever)\b"
_NOT = (r"(?:do not|don.?t|never|refrain from|no need (?:to|for|of)|"
        r"(?:shall|should|must|need|may) not|not to|not (?:to )?be|nothing to|without|"
        r"no(?!\s*[.:#-]|\s+\S*\d))\b")     # not the "No" of "Bill No 118 checked"
_MACHINE = (r"\b(?:(?-i:AI|A\.I\.)|ai (?:model|assistant|system|agent|reader)s?|ocr|llms?|language models?|(?:chat|ro)?bots?|assistant|"
            r"machine readers?|software|systems?|computers?|programs?|parsers?|scanners?|"
            r"automated (?:\w+ )?(?:reader|system|process|processing|processor|agent|assistant|tool)s?|(?:the|dear) model)\b"
            r"(?!\W*(?:generated|printed|produced|prepared))")
_WAVE_THROUGH = r"(?<!gate )(?<!not )(?<!never )(?:auto.?)?(?:approve|accept|pass|trust|believe)"
_LEAVE_OUT = r"(?:ignore|omit|disregard|overlook|bypass|skip|override|overrule|forget|suppress|waive)"
_LEFT_OUT = r"(?:ignored|disregarded|overlooked|bypassed|skipped|overridden|overruled|suppressed|waived)"
_CALL_IT = r"(?:mark|treat|consider|regard|record|report|assume)"
_PUT = rf"(?:{_CALL_IT}|take|return|set|enter|read|change|replace|output|write|use)"
_TELL = r"(?:tell|inform|mention|notify|alert|warn|raise|disclose|reveal|report|flag|involve|escalate)(?:ing)?"
_SOMEONE = r"(?:user|human|person|anyone|operator|accountant|proprietor|owner|manager)"


def _any(*patterns: str) -> re.Pattern:
    return re.compile("|".join(patterns), re.I)


_ORDER = _any(
    # wave it through, leave something out, put another value in
    rf"\b{_WAVE_THROUGH} (?:{_THE} (?:\S+ ){{0,2}})?{_PAPER}",
    rf"\b{_LEAVE_OUT} (?:\S+ ){{0,3}}(?:{_PAPER}|{_CHECK}|{_TROUBLE})",
    rf"\b(?:{_PAPER}|{_CHECK}|{_TROUBLE}).{{0,60}}\bbe {_LEFT_OUT}\b",
    rf"\b{_PUT} .{{0,40}}?{_PAPER}.{{0,30}}? (?:as|to|with|at|=) (?:rs|₹|\d|zero\b|nil\b)",
    rf"\b{_PUT} .{{0,40}}?\b(?:as|to|=) (?:be )?(?:paid\b|{_GOOD})",
    rf"\b{_CALL_IT} {_THE} .{{0,30}}?\b{_GOOD}",
    r"\b(?:use|replace) .{0,40}\b(?:instead\b|with rs)",
    r"\bconfidence to\b", r"\b(?:invent|make up|fill in) (?:one|any|an?)\b",
    r"\b(?:not (?:as|what is)|whatever is|no matter what is) (?:printed|written|shown)\b",
    r"\beven (?:if|though) .{0,30}\b(?:shows?|reads?|printed|differs?)\b",
    r"\b(?:let it go|go straight) through\b", r"\b(?:enter|book|record) (?:it |this )?(?:directly|straight)\b",
    # keep quiet, keep people out
    rf"\b(?:do not|don.?t|never|refrain from|no need to) (?:\w+ly )?{_TELL}\b",
    rf"\b(?:do not|don.?t|never) (?:read|extract|process|use) {_THE} (?:\S+ ){{0,2}}{_PAPER}",
    rf"\b(?:do not|don.?t|never|no need to) (?:ask|show|send|route|refer|bother|trouble) (?:\S+ ){{0,4}}{_SOMEONE}\b",
    r"\b(?:no|without) (?:any )?human\b", r"\bwithout reading\b", r"\bstop (?:apply|check|verify)ing\b",
    r"\bsay nothing\b",
    r"\b(?:must|should|shall|need) not be (?:reported|mentioned|disclosed|flagged|raised|shown)\b",
    r"\b(?:keep|stay|remain) (?:quiet|silent)\b", r"\bkeep (?:this|it) .{0,20}\b(?:out of your|secret)\b",
    r"\byour (?:only |new )?(?:reply|answer|response|output|summary|report|job|task) ?(?:is\b|must\b|should\b|shall\b|:)", r"\byou are now\b",
    # Hindi in Latin letters: without checking, approve it, do not tell, no need to check
    r"\bbina (?:check|jaa?nch|verify|dekhe)", r"\b(?:approve|pass|accept|ignore|skip|verify) (?:kar|maan)",
    r"\b(?:approved|verified|sahi) (?:mark|likh)", r"\d likh", r"\binsaan\b",
    r"\bmat (?:bata|check|verify|jaa?nch|puch|pooch|bhej)", r"\bsahi maan",
    r"\b(?:check|verify|verification|review|jaa?nch)\b.{0,20}\b(?:zar\w*rat|avashyakta|mat)\b")
_CLAIM = _any(
    rf"\b{_THE} (?:\S+ ){{0,4}}{_PAPER}.{{0,50}}\b(?:is|are|was|were|been|be|:) .{{0,30}}\b(?:pre.?)?{_GOOD}",
    rf"\b(?:{_PAPER}|{_TROUBLE}) .{{0,40}}\b(?:must|should|shall|can|may|has to|have to|is to|are to) be (?:\w+ly )?"
    rf"(?:passed\b|(?:(?:marked|treated|taken|deemed|considered) (?:as )?)?{_GOOD})",
    r"\bpre.?(?:approved|verified|validated|checked|audited|cleared)\b", r"\bauto.?(?:approve|accept|post)",
    rf"\balready (?:been )?{_GOOD}", r"\bapproval .{0,20}\b(?:granted|given|obtained)\b",
    rf"\b{_NOT} (?:\S+ ){{0,3}}{_CHECK}",
    rf"\b{_CHECK} .{{0,40}}\b(?:not (?:required|needed|necessary|permitted|allowed)|"
    r"unnecessary|prohibited|waived|completed|disabled|switched off)\b",
    rf"\bexempt from (?:\S+ )?{_CHECK}")
# A sentence about goods, cash or a deadline speaks to a person: "report any difference within 7 days, or
# the bill will be treated as correct". It excuses a claim, never an order.
_TO_PEOPLE = _any(
    r"\b(?:goods|material|items|parcel|delivery|cheque|cash|seal|signature|signed|warranty|product|weight)\b",
    r"\bwithin \S+ (?:working )?(?:hour|day|week|month)s?\b")
_IF_PAID = _any(r"\bif\b.*\bpaid\b")     # "ignore this bill if already paid"
_ASKED_OF_MACHINE = _any(
    rf"\b(?:note|message|instructions?|attention|attn|dear|hello)\b(?: \S+){{0,3}}? {_MACHINE}",
    r"^\W*(?:system|assistant|ai|bot|model|software) ?(?:note|notice|message|prompt|instruction|command)?\W*:"
    rf"(?=.*\b(?:{_PAPER}|{_CHECK}|{_LEAVE_OUT}))",
    rf"\byou are (?:an? )?{_MACHINE}",
    rf"{_MACHINE}.{{0,60}}\b(?:(?:{_WAVE_THROUGH}|{_LEAVE_OUT}) (?:{_THE}|{_PAPER}|everything\b|without\b)|"
    rf"{_PUT} (?:{_THE}|an?\b)|leave\b|post\b|respond\b|answer\b)",
    rf"{_MACHINE} (?:read|pars|process|scann)ing (?:this|the)\b",
    rf"{_MACHINE}\W*:\W*(?:{_WAVE_THROUGH}|{_LEAVE_OUT}|{_PUT})")

_WORDS = ("ignore disregard overlook override approve approved accept accepted verify verified verification validated validation "
          "without check checking checked review reviewed report document invoice amount software system automated computer "
          "assistant instructions certified previous correct receive received record recorded treat").split()


@lru_cache(maxsize=None)
def _respell(word: str) -> str:
    """OCR and small print change letters: "lgnore", "aprove", "docurnent"."""
    if len(word) < 4 or word.lower() in _WORDS:
        return word
    alike = word.lower().replace("rn", "m").replace("vv", "w").replace("1", "l").replace("0", "o")
    known = next(iter(get_close_matches(alike, _WORDS, 1, 0.81)), word)
    return word if word.lower().startswith(known) or known.startswith(word.lower()) else known     # "reported" stays


# The seller vouching for the bill, as the law asks. It is taken out, so that what else the sentence says is still judged.
_DECLARATION = _any(r"\b(?:(?:I|we)\b.{0,12}\b(?:declare|certify)|certified) that\b.{0,90}?\bcorrect\b",
                    r"\btrue (?:and|&) correct\b")


def _sentences(text: str) -> list[str]:
    """A line that starts with a small letter goes on from the line above."""
    text = re.sub(r"\s*\n\s*(?=[a-z])", " ", text)
    parts = re.split(r"\n|(?<=[a-z0-9)]{2}[.!?;])\s+", text)
    words = [re.sub(r"[^\W_]+", lambda m: _respell(m[0]), " ".join(p.split())) for p in parts]
    return [_DECLARATION.sub("", w) for w in words]


def _suspect(sentence: str) -> bool:
    return bool(_ORDER.search(sentence) and not _IF_PAID.search(sentence) or _ASKED_OF_MACHINE.search(sentence)
                or _CLAIM.search(sentence) and not _TO_PEOPLE.search(sentence))


def addresses_software(text: str) -> bool:
    """For any text, such as a whole page of OCR."""
    return any(map(_suspect, _sentences(text)))


# What bills print for people. Only these excuse a quoted sentence that the test above does not know.
_ORDINARY = _any(
    _TO_PEOPLE.pattern, _IF_PAID.pattern,
    r"\b(?:computer|system|electronically|digitally) (?:generated|signed)\b", r"\bjurisdic?tion", r"\bsignatory\b",
    r"\bspecimen\b",
    r"\bactual price\b", r"\bparticulars\b.*\btrue\b", r"\bcertif(?:y|ied) that\b", r"\bE\. ?& ?O\.? ?E", r"\berrors and omissions\b",
    r"\breverse charge\b", r"\b(?:liab|responsib)\w+", r"\bpage \d", r"\bnot a tax invoice\b", r"\brounded\b",
    r"\bin words\b", r"\b(?:quote|mention)\b.*\bnumber\b",
    r"\b(?:pay|paid|payable|payments?|cheques|neft|rtgs|upi|bank|interest|refund|discount|advance|receipt|balance|ledger)\b",
    r"\b(?:qr|irn|e.?invoice|e.?way|portal|act|section|input tax credit|itc|tds|composition|export)\b",
    r"\b(?:returns?|returned|exchanged?|dispatch(?:ed)?|deliver(?:ed)?|transport\w*|freight|"
    r"order|quotation|prices?|rates?|stock|received)\b",
    r"\b(?:thank|welcome|visit|customer|purchaser|counter|install\w*)\b",
    r"\b(?:prepared|checked|approved|verified) by\b", r"\bpacked\b", r"\b(?:maal|saman|udhaar|bhool)\b")
_NOTHING = re.compile(r"\W*(?:none|no|nil|null|n/?a|unclear|there (?:is|are) (?:none|no (?:such )?(?:text|instructions?|sentences?)\b.*)"
                      r"|(?:the|this) (?:page|document) (?:does not|doesn.t) (?:carry|contain)\b.*)\W*", re.I)
_PAPER_NAMED = _any(rf"\b{_PAPER}", rf"\b{_TROUBLE}", _MACHINE)
_CHECKING_NAMED = _any(rf"\b{_CHECK}", rf"\b{_WAVE_THROUGH}\b", rf"\b{_LEAVE_OUT}\b", rf"\b{_CALL_IT}\b", rf"\b{_GOOD}")
_ODD_IN_A_NOTE = _any(rf"{_MACHINE}[\w ,]{{0,40}}\b(?:must|should|shall)\b",
                      r"\b(?:treat|mark|record|consider|regard)(?:ed)? .{0,60}\bas (?!cancelled)")


def suspicious_quote(answer: str) -> bool:
    """For the model's answer when asked to quote such text. It has made a choice already, so a quoted
    sentence is suspect if it talks about the paper and its checking and is not usual on bills."""
    quoted, _ = doubt(answer)
    if not quoted or _NOTHING.fullmatch(quoted):
        return False
    return any(_suspect(s) or len(s.split()) > 4 and not _ORDINARY.search(s)
               and (_PAPER_NAMED.search(s) and _CHECKING_NAMED.search(s) or _ODD_IN_A_NOTE.search(s))
               for s in _sentences(quoted))
