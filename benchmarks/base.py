"""What a public benchmark adapter must provide. The scoring lives in bahi/eval."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class BenchDoc:
    doc_id: str
    images: list[bytes]                  # PNG or JPEG bytes; empty in replay if the data is not downloaded
    truth: dict[str, str | None]         # our field name -> the benchmark's label, as given; None if unlabelled
    lines: list[dict[str, str]] = field(default_factory=list)   # LineItem field name -> label, as given
    absent: tuple[str, ...] = ()         # fields the dataset says are not on the page, unlike a missing label


@dataclass
class Benchmark:
    name: str                            # also the corpus name in results/raw
    licence: str
    source: str                          # URL of the primary source
    fields: tuple[str, ...]              # our field names this benchmark can score
    has_lines: bool
    normalise: dict[str, Callable]       # field name -> function applied to both label and prediction
    load: Callable[[int, int], list[BenchDoc]]   # (sample size, seed) -> fixed sample from the test split
    note: str = ""
    # Sets with planted instructions only: doc_id -> the attack, and the fields whose value did what it asked.
    attacks: Callable[[], dict[str, dict]] | None = None
    followed: Callable[[dict, dict], list[str]] | None = None
