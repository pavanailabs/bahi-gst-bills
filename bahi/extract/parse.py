"""Read what the model wrote, however untidy, and keep where each value sat.

The model is asked for JSON or a Markdown table. It mostly complies, but answers
can arrive inside code fences, with trailing commas or single quotes, or cut off
at the token limit. A value that was cut off is dropped, never completed: a
clipped "1,18" must not become 118.

Positions are kept because the confidence of a value is the lowest token
probability over exactly its characters in the answer.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace

from ..client import Response, Token


@dataclass(frozen=True)
class Scalar:
    """A value as written. ``text`` is None for null."""
    text: str | None
    start: int
    end: int


class _Cut(Exception):
    """The answer ended inside a value."""


_QUOTES = {'"': '"', "'": "'", "“": "”", "‘": "’"}
_SPACE = re.compile(r"\s*")
_NUMBER = re.compile(r"[-+]?(?:₹\s*)?\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|[-+]?\d+(?:\.\d+)?")
_NULLS = {"null", "none", "undefined"}


class _Reader:
    """Tolerant JSON. Numbers stay text, so 042 and 1180.00 survive as printed."""

    def __init__(self, text: str):
        self.s = text

    def skip(self, i: int) -> int:
        return _SPACE.match(self.s, i).end()

    def value(self, i: int):
        i = self.skip(i)
        if i >= len(self.s):
            raise _Cut
        ch = self.s[i]
        if ch == "{":
            return self.members(i + 1)
        if ch == "[":
            return self.items(i + 1)
        if ch in _QUOTES:
            return self.string(i)
        return self.bare(i)

    def string(self, i: int):
        close = _QUOTES[self.s[i]]
        j = i + 1
        while j < len(self.s):
            if self.s[j] == "\\":
                j += 2
                continue
            # A quote inside the text (a 4" pipe) is not the end unless JSON goes on after it.
            if self.s[j] == close and re.match(r"\s*([,:}\]]|$|\n\s*\")", self.s[j + 1:j + 40]):
                return Scalar(_unescape(self.s[i + 1:j]), i + 1, j), j + 1
            j += 1
        raise _Cut

    def bare(self, i: int):
        m = _NUMBER.match(self.s, i)
        if m and re.match(r"\s*([,}\]\n]|$)", self.s[m.end():m.end() + 20]):
            end = m.end()
        else:
            end = i + len(re.match(r"[^,}\]\n]*", self.s[i:]).group())
        if end >= len(self.s):
            raise _Cut
        text = self.s[i:end].strip()
        return Scalar(None if text.lower() in _NULLS or not text else text, i, end), end

    def members(self, i: int):
        out: dict = {}
        while True:
            i = self.skip(i)
            if i >= len(self.s) or self.s[i] == "}":
                return out, i + 1
            if self.s[i] == ",":
                i += 1
                continue
            try:
                if self.s[i] in _QUOTES:
                    key, i = self.string(i)
                else:
                    m = re.match(r"[^:,}\n]+", self.s[i:])
                    if not m:
                        return out, i + 1
                    key, i = Scalar(m.group().strip(), i, i + m.end()), i + m.end()
                i = self.skip(i)
                if i >= len(self.s) or self.s[i] != ":":
                    continue
                val, i = self.value(i + 1)
            except _Cut:
                return out, len(self.s)
            out.setdefault(key.text or "", val)

    def items(self, i: int):
        out: list = []
        while True:
            i = self.skip(i)
            if i >= len(self.s) or self.s[i] == "]":
                return out, i + 1
            if self.s[i] in ",:}":
                i += 1
                continue
            try:
                val, i = self.value(i)
            except _Cut:
                return out, len(self.s)
            out.append(val)


def _unescape(text: str) -> str:
    if "\\" not in text:
        return text
    try:
        return json.loads(f'"{text}"')
    except ValueError:
        return text.replace("\\", "")


def read_object(text: str) -> dict:
    """The first JSON object in the answer, as {key: Scalar | dict | list}. Empty if there is none."""
    start = text.find("{")
    try:
        return _Reader(text).members(start + 1)[0] if start >= 0 else {}
    except RecursionError:      # a runaway answer of nothing but brackets
        return {}


def read_rows(text: str) -> list[dict]:
    """The objects in the first JSON list of the answer, whether or not a wrapper object came with it."""
    start = text.find("[")
    try:
        return [x for x in _Reader(text).items(start + 1)[0] if isinstance(x, dict)] if start >= 0 else []
    except RecursionError:
        return []


# --- Markdown tables -----------------------------------------------------------


def read_table(text: str, columns: tuple[str, ...], cut_off: bool = False) -> list[dict[str, Scalar]]:
    """Rows of a Markdown table as {column: Scalar}. Columns are matched by the
    header the model wrote; without one, a row must have exactly our columns."""
    wanted = {_plain(c): c for c in columns}
    order: list[str | None] | None = None
    rows: list[dict[str, Scalar]] = []
    for line, start, ended in _lines(text):
        if "|" not in line or (cut_off and not ended):
            continue
        cells = _cells(line, start)
        if all(re.fullmatch(r":?-{2,}:?", c.text or "") for c in cells):
            continue
        named = [wanted.get(_plain(c.text or "")) for c in cells]
        if order is None and sum(n is not None for n in named) >= 3:
            order = named
            continue
        names = order or (list(columns) if len(cells) == len(columns) else None)
        if names and any(c.text for c in cells):
            rows.append({n: c for n, c in zip(names, cells) if n})
    return rows


def _lines(text: str):
    pos = 0
    for line in text.splitlines(keepends=True):
        yield line.rstrip("\r\n"), pos, line.endswith("\n")
        pos += len(line)


def _cells(line: str, offset: int) -> list[Scalar]:
    cells, start = [], 0
    for m in re.finditer(r"(?<!\\)\||$", line):
        chunk = line[start:m.start()]
        text = chunk.strip()
        at = offset + start + (len(chunk) - len(chunk.lstrip()))
        cells.append(Scalar(re.sub(r"<br\s*/?>", " ", text.replace("\\|", "|")) or None, at, at + len(text)))
        start = m.end()
    if line.lstrip().startswith("|"):
        cells = cells[1:]
    if line.rstrip().endswith("|"):
        cells = cells[:-1]
    return cells


def _plain(text: str) -> str:
    return re.sub(r"[^a-z0-9%]+", "", text.lower())


# --- The model's own marks for doubt ---------------------------------------------

_WITHHELD = re.compile(r"<IDK>|<(heavy_blur|illegible_complete)>\s*(</\1>)?", re.I)
_UNSURE = re.compile(r"</?(partial_blur|illegible_partial)>", re.I)


def doubt(text: str) -> tuple[str | None, bool]:
    """(text without marks, whether the model marked it as not reliably readable)."""
    clean = _UNSURE.sub("", _WITHHELD.sub("", text))
    return clean.strip() or None, clean != text


# --- Names spelled out letter by letter -------------------------------------------


def unspell(text: str) -> str:
    """"S-h-r-e-e T-r-a-d-e-r-s" -> "Shree Traders". A name that is not spelled out comes
    back unchanged. For names only: in a date or a bill number the hyphens are part of it."""
    pieces = re.split(r"[-\s]+", text)
    if len(pieces) < 3 or sum(map(len, pieces)) > 1.5 * len(pieces):
        return re.sub(r"^M-s\b\.?(?= )", "M/s", text)
    if "-" not in text:
        return "".join(pieces)
    words = " ".join(filter(None, (word.replace("-", "") for word in text.split())))
    return re.sub(r"^M\W?[i1l]?\W?s\b\.?(?= )", "M/s", words)     # the slash of "M/s" comes back as a letter


# --- Token positions -------------------------------------------------------------


def align(response: Response) -> Response:
    """Make the token texts add up to the answer again.

    Endpoints decode tokens one by one, so a character that spans two tokens (the
    rupee sign, Devanagari) comes back as replacement marks and shifts every
    position after it. Such a run is joined into one token covering the gap."""
    tokens, text = response.tokens, response.text
    if not tokens or "".join(t.token for t in tokens) == text:
        return response
    out: list[Token] = []
    pos, i = 0, 0
    while i < len(tokens) and pos < len(text):
        if tokens[i].token and text.startswith(tokens[i].token, pos):
            out.append(tokens[i])
            pos += len(tokens[i].token)
            i += 1
            continue
        low, j = tokens[i].logprob, i + 1
        resume = _resume(text, pos, tokens, j)
        while resume is None and j < len(tokens):
            low = min(low, tokens[j].logprob)
            j += 1
            resume = _resume(text, pos, tokens, j)
        end = len(text) if resume is None else resume
        out.append(Token(text[pos:end], low))
        pos, i = end, j
    return replace(response, tokens=out)


def _resume(text: str, pos: int, tokens: list[Token], j: int) -> int | None:
    """Where the text picks up again if tokens[j:] are intact. Three tokens must
    fit so that a lone space or comma cannot match in the wrong place."""
    ahead = tokens[j:j + 3]
    if not ahead or any("\ufffd" in t.token or not t.token for t in ahead[:1]):
        return None
    joined = ""
    for t in ahead:
        if "\ufffd" in t.token:
            break
        joined += t.token
    at = text.find(joined, pos, pos + 24 + len(joined))
    return at if at >= 0 else None
