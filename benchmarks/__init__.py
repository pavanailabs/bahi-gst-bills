"""Public benchmarks, keyed by corpus name."""

from . import cord, fatura
from .base import Benchmark

ALL: dict[str, Benchmark] = {m.BENCHMARK.name: m.BENCHMARK for m in (cord, fatura)}
