"""uv run python -m benchmarks.download: fetch the datasets into benchmarks/data/ and rebuild the labels."""

from . import cord, fatura, indian_gst

if __name__ == "__main__":
    cord.download()
    fatura.download()
    indian_gst.download()
