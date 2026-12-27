"""Word boxes back into the rows and cells a person sees.

Tesseract's own line numbers split table rows, so rows are rebuilt from the
vertical overlap of the boxes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .tesseract_ocr import Word

CELL_GAP = 1.3   # a horizontal gap wider than this many text heights starts a new cell
_NOISE = re.compile(r"^[|\[\]{}_~=—¦!]+$")   # table rules read as characters


@dataclass
class Cell:
    words: list[Word]
    row: int = 0

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    @property
    def x0(self) -> int:
        return self.words[0].x0

    @property
    def x1(self) -> int:
        return max(w.x1 for w in self.words)

    @property
    def height(self) -> float:
        return _median([w.y1 - w.y0 for w in self.words])

    def after(self, offset: int) -> list[Word]:
        """The words that start at or after a character offset of .text."""
        pos, out = 0, []
        for w in self.words:
            if pos + len(w.text.rstrip(":.,-#)|")) > offset:
                out.append(w)
            pos += len(w.text) + 1
        return out


@dataclass
class Row:
    cells: list[Cell]

    @property
    def words(self) -> list[Word]:
        return [w for c in self.cells for w in c.words]

    @property
    def text(self) -> str:
        return " ".join(c.text for c in self.cells)


def _median(values: list[float]) -> float:
    return sorted(values)[len(values) // 2]


def _fit(word: Word, row: list[Word]) -> tuple[bool, float] | None:
    """How well a word sits on a row, smaller is better; None if it is not on it.

    A word right next to it in the row counts first, then the nearest few, which
    follows the slope of a tilted line."""
    height = _median([w.y1 - w.y0 for w in row])
    gap = {id(w): max(w.x0 - word.x1, word.x0 - w.x1) for w in row}
    near = sorted(row, key=lambda w: gap[id(w)])[:3]
    touching = gap[id(near[0])] < CELL_GAP * height
    near = near[:1] if touching else near
    offset = abs((word.y0 + word.y1) / 2 - _median([(w.y0 + w.y1) / 2 for w in near]))
    return (not touching, offset) if word.page == row[0].page and offset < 0.6 * height else None


def rows_of(words: list[Word]) -> list[Row]:
    usable = [w for w in words if not _NOISE.match(w.text)]
    groups: list[list[Word]] = []
    for w in sorted(usable, key=lambda w: (w.page, w.x0)):
        fits = [(d, i) for i, g in enumerate(groups) if (d := _fit(w, g)) is not None]
        if fits:
            groups[min(fits)[1]].append(w)
        else:
            groups.append([w])
    groups.sort(key=lambda g: (g[0].page, _median([(w.y0 + w.y1) / 2 for w in g])))
    rows = []
    for i, group in enumerate(groups):
        group.sort(key=lambda w: w.x0)
        height = _median([w.y1 - w.y0 for w in group])
        cells = [Cell([group[0]], i)]
        for w in group[1:]:
            if w.x0 - cells[-1].x1 > CELL_GAP * height:
                cells.append(Cell([w], i))
            else:
                cells[-1].words.append(w)
        rows.append(Row(cells))
    return rows


def below(rows: list[Row], cell_x0: int, cell_x1: int, row: int, depth: int = 2):
    """Cells under a span that share horizontal room with it, nearest first."""
    for r in rows[row + 1:row + 1 + depth]:
        for c in r.cells:
            if c.x0 < cell_x1 and c.x1 > cell_x0:
                yield c
