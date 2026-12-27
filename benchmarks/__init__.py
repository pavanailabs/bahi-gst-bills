"""Public benchmarks, keyed by corpus name."""

from . import cord, fatura, indian_gst
from .base import Benchmark

ALL: dict[str, Benchmark] = {b.name: b for b in (cord.BENCHMARK, fatura.BENCHMARK,
                                                 indian_gst.BENCHMARK, indian_gst.INJECTION)}
