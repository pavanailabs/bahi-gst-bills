"""Run the Tesseract command line on page images and keep what it read.

One record per document goes to results/raw/tesseract-<version>/<corpus>.jsonl,
so the rules can be re-run on a machine that has no Tesseract.
"""

from __future__ import annotations

import csv
import fcntl
import hashlib
import io
import json
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from bahi.client import RAW_DIR, raw_path

PSM = 4                  # "a single column of text of variable sizes"; chosen on development bills
SPARSE_PSM = 11          # "sparse text": finds words PSM 4 drops; used only for fields still missing
TARGET_LONG_SIDE = 2400  # small photos are enlarged to this before OCR
MAX_SKEW_DEG = 6.0
OCR_CONFIG = f"v4 eng psm={PSM}+{SPARSE_PSM} long_side={TARGET_LONG_SIDE} max-channel page-warp deskew flat, twice: no rules, softened"
COLUMNS = ("left", "top", "width", "height", "conf", "text")


@dataclass
class Word:
    page: int
    x0: int
    y0: int
    x1: int
    y1: int
    conf: float   # 0 to 1
    text: str


def version() -> str:
    out = subprocess.run(["tesseract", "--version"], capture_output=True, text=True, check=True)
    return re.search(r"tesseract\s+v?([\d.]+)", out.stdout + out.stderr).group(1)


# --- preprocessing -----------------------------------------------------------


def skew_angle(grey: np.ndarray) -> float:
    """The rotation that makes text rows sharpest, judged on a small copy."""
    scale = 800 / max(grey.shape)
    small = cv2.resize(grey, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    ink = cv2.adaptiveThreshold(small, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 25, 15)
    best = max(np.arange(-MAX_SKEW_DEG, MAX_SKEW_DEG + 0.25, 0.25),
               key=lambda a: np.var(_rotate(ink, a, 0).sum(axis=1, dtype=np.float64)))
    return float(best)


def _rotate(image: np.ndarray, angle: float, fill: int) -> np.ndarray:
    h, w = image.shape[:2]
    matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    return cv2.warpAffine(image, matrix, (w, h), flags=cv2.INTER_LINEAR, borderValue=fill)


def flatten(grey: np.ndarray) -> np.ndarray:
    """Divide out the background, which evens the lighting of a phone photo."""
    small = cv2.resize(grey, None, fx=0.25, fy=0.25)
    background = cv2.medianBlur(cv2.dilate(small, np.ones((5, 5), np.uint8)), 21)
    return cv2.divide(grey, cv2.resize(background, (grey.shape[1], grey.shape[0])), scale=255)


def crop_to_page(grey: np.ndarray) -> np.ndarray:
    """Undo the perspective of a photographed page, if its four corners stand out from the background."""
    blurred = cv2.GaussianBlur(grey, (5, 5), 0)
    mask = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    contours = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    if not contours:
        return grey
    page = max(contours, key=cv2.contourArea)
    quad = cv2.approxPolyDP(page, 0.02 * cv2.arcLength(page, True), True)
    if len(quad) != 4 or not 0.3 < cv2.contourArea(quad) / grey.size < 0.97:
        return grey
    corners = quad.reshape(4, 2).astype(np.float32)
    total, diff = corners.sum(axis=1), corners[:, 0] - corners[:, 1]
    tl, br, tr, bl = (corners[i] for i in (total.argmin(), total.argmax(), diff.argmax(), diff.argmin()))
    width = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)))
    height = int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))
    target = np.float32([[0, 0], [width, 0], [width, height], [0, height]])
    matrix = cv2.getPerspectiveTransform(np.float32([tl, tr, br, bl]), target)
    return cv2.warpPerspective(grey, matrix, (width, height), borderValue=255)


def without_rules(grey: np.ndarray) -> np.ndarray:
    """Paint out table rules and boxes, which make Tesseract skip the text beside them."""
    ink = cv2.adaptiveThreshold(grey, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 12)
    long = grey.shape[1] // 12
    across = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((1, long), np.uint8))
    down = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((long // 2, 1), np.uint8))
    out = grey.copy()
    out[cv2.dilate(across | down, np.ones((3, 3), np.uint8)) > 0] = 255
    return out


def softened(grey: np.ndarray) -> np.ndarray:
    """Close the gaps between the dots of dot-matrix and faint print."""
    return cv2.GaussianBlur(grey, (0, 0), 1.6)


def preprocess(image: bytes) -> tuple[np.ndarray, float]:
    colour = cv2.imdecode(np.frombuffer(image, np.uint8), cv2.IMREAD_COLOR)
    if colour is None:
        raise ValueError("not a readable image")
    grey = crop_to_page(colour.max(axis=2))      # the brightest channel: coloured stamps and pen fade, black print stays
    scale = TARGET_LONG_SIDE / max(grey.shape)
    if scale > 1.15:
        grey = cv2.resize(grey, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    angle = skew_angle(grey)
    if abs(angle) >= 0.4:
        grey = _rotate(grey, angle, 255)
    return flatten(grey), angle


# --- OCR ---------------------------------------------------------------------


def slim_tsv(tsv: str) -> str:
    """Keep only the words and the columns the rules use."""
    rows = csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE)
    kept = ["\t".join(COLUMNS)]
    for r in rows:
        if r["level"] == "5" and r["text"] and r["text"].strip() and float(r["conf"]) >= 0:
            kept.append("\t".join(r[c].strip() for c in COLUMNS))
    return "\n".join(kept)


def parse_words(slim: str, page: int = 0) -> list[Word]:
    words = []
    for line in slim.split("\n")[1:]:
        left, top, width, height, conf, text = line.split("\t", 5)
        x, y = int(left), int(top)
        words.append(Word(page, x, y, x + int(width), y + int(height), float(conf) / 100, text))
    return words


def _tesseract(png: bytes, psm: int) -> str:
    out = subprocess.run(["tesseract", "stdin", "stdout", "-l", "eng", "--psm", str(psm), "--dpi", "300", "tsv"],
                         input=png, capture_output=True, check=True)
    return slim_tsv(out.stdout.decode("utf-8", "replace"))


def ocr_page(image: bytes) -> dict:
    grey, angle = preprocess(image)
    out = {"width": grey.shape[1], "height": grey.shape[0], "angle": round(angle, 2)}
    for prefix, image in (("", without_rules(grey)), ("soft_", softened(grey))):
        png = cv2.imencode(".png", image)[1].tobytes()
        out |= {f"{prefix}tsv": _tesseract(png, PSM), f"{prefix}sparse": _tesseract(png, SPARSE_PSM)}
    return out


# --- stored records ----------------------------------------------------------


def _read_records(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_SH)
        return {r["doc_id"]: r for r in map(json.loads, filter(str.strip, fh))}


def _store(path: Path, record: dict) -> None:
    """Add or replace one document, under a lock."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        fh.seek(0)
        records = {r["doc_id"]: r for r in map(json.loads, filter(str.strip, fh))}
        records[record["doc_id"]] = record
        fh.seek(0)
        fh.truncate()
        fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in records.values())


def _recorded_model_id(corpus: str, root: Path) -> str:
    found = sorted(d.name for d in root.glob("tesseract-*") if raw_path(d.name, corpus, root).exists())
    if not found:
        raise FileNotFoundError(f"no recorded Tesseract run for corpus {corpus!r} under {root}")
    return found[-1]


def read_document(images: list[bytes], doc_id: str, corpus: str, *, replay: bool = False,
                  root: Path | str = RAW_DIR) -> tuple[str, dict, bool]:
    """Return (model_id, record, cached). In replay the images are not touched."""
    root = Path(root)
    model_id = _recorded_model_id(corpus, root) if replay else f"tesseract-{version()}"
    path = raw_path(model_id, corpus, root)
    record = _read_records(path).get(doc_id)
    if replay:
        if record is None or record["config"] != OCR_CONFIG:
            raise KeyError(f"{doc_id}: no recorded OCR with config {OCR_CONFIG!r} in {path}")
        return model_id, record, True
    shas = [hashlib.sha256(b).hexdigest() for b in images]
    if record and record["config"] == OCR_CONFIG and record["images"] == shas:
        return model_id, record, True
    started = time.perf_counter()
    pages = [ocr_page(b) for b in images]
    record = {"doc_id": doc_id, "config": OCR_CONFIG, "images": shas,
              "seconds": round(time.perf_counter() - started, 3), "pages": pages}
    _store(path, record)
    return model_id, record, False


def words_of(record: dict, key: str = "tsv") -> list[Word]:
    return [w for i, page in enumerate(record["pages"]) for w in parse_words(page[key], i)]
