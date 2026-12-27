"""uv run python -m benchmarks.download: fetch both datasets into benchmarks/data/ and rebuild the labels."""

from . import cord, fatura

if __name__ == "__main__":
    cord.download()
    fatura.download()
