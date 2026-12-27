import argparse
import re
from pathlib import Path

from .server import serve


def default_name(model_dir: Path) -> str:
    """The served name carries weights and precision, so cached answers never mix."""
    return re.sub(r"[^a-z0-9.]+", "-", model_dir.resolve().name.lower())


def main():
    p = argparse.ArgumentParser(description="Serve a local MLX build of Patram 1.5 over an OpenAI-compatible API")
    p.add_argument("--model-dir", type=Path, default=Path("models/Patram1.5-7B-mlx-4bit"))
    p.add_argument("--runtime-dir", type=Path, help="folder with patram_mlx.py, when the weights folder has none "
                   "(the official BF16 weights): use the 4-bit build's folder")
    p.add_argument("--name", help="served model name (default: from the folder name)")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8077)
    p.add_argument("--prefix-slots", type=int, default=2, help="pages whose image state is kept; 0 turns reuse off")
    p.add_argument("--log", type=Path, help="append one JSON line of timings per request")
    a = p.parse_args()
    serve(a.model_dir, a.name or default_name(a.model_dir), a.host, a.port, a.prefix_slots, a.log,
          a.runtime_dir)


main()
