"""The committed web demo still matches the app. No network and no browser."""

from __future__ import annotations

import getpass
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from docs import webdemo

DEMO = webdemo.OUT


def files(folder: Path) -> dict[str, bytes]:
    """Every file, with zips opened: compressed bytes may differ between machines."""
    found = {}
    for path in sorted(p for p in folder.rglob("*") if p.is_file() and p.name != ".DS_Store"):
        name = path.relative_to(folder).as_posix()
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as zf:
                found |= {f"{name}/{m}": zf.read(m) for m in zf.namelist()}
        else:
            found[name] = path.read_bytes()
    return found


@pytest.fixture()
def unpacked(tmp_path) -> Path:
    with zipfile.ZipFile(DEMO / "bahi.zip") as zf:
        zf.extractall(tmp_path)
    return tmp_path


def test_replacements_match_the_app():
    pages = webdemo.page_files()    # raises when an exact replacement no longer fits
    for name, text in pages.items():
        assert (DEMO / name).read_text(encoding="utf-8") == text, f"{name} is out of date; run docs.webdemo again"


def test_a_changed_app_fails_loudly():
    with pytest.raises(ValueError, match="found 0"):
        webdemo.replaced("nothing here", "/api/", "api/", 1)


def test_demo_is_what_the_generator_makes_now(unpacked, tmp_path_factory):
    [batch] = (unpacked / "library").iterdir()
    for page in (DEMO / "pages").iterdir():
        (batch / "pages" / page.name).write_bytes(page.read_bytes())
    again = tmp_path_factory.mktemp("again") / "demo"
    webdemo.build(unpacked / "library", again)
    old, new = files(DEMO), files(again)
    assert sorted(old) == sorted(new)
    assert [n for n in old if old[n] != new[n]] == []


def test_nothing_private_is_published():
    published = files(DEMO)
    assert published
    for name, body in published.items():
        if not name.startswith("pages/"):
            webdemo.check_private(name, body)
        assert getpass.getuser().encode() not in body, name


# Runs in a fresh interpreter that sees the packed code, not the repository's.
PACKED = """
import json, sys
from pathlib import Path
for name in ("PIL", "requests", "numpy", "pypdfium2", "cv2"):
    sys.modules[name] = None
root, demo = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(root / "code"))
from app.store import Library
from app.web import create_app
from app.worker import Worker
import app, bahi
assert all(Path(m.__file__).is_relative_to(root) for m in (app, bahi))
client = create_app(Library(root / "library"), Worker()).test_client()
saved = json.loads((demo / "snapshots.json").read_text(encoding="utf-8"))
for url, answer in saved["api"].items():
    assert client.get("/" + url).json == answer, url
batch = saved["api"]["api/batches"]["batches"][0]["id"]
for which, file in saved["files"].items():
    got = client.get(f"/api/batches/{batch}/export/{which}", buffered=True)
    assert got.data == (demo / file["path"]).read_bytes(), which
    assert file["name"] in got.headers["Content-Disposition"]
made = client.post(f"/api/batches/{batch}/bills/0001/decide", headers={"X-Bahi": "1"},
                   json={"target": "out", "action": "confirm"})
assert made.status_code == 200 and made.json["left_out"]
"""


def test_packed_code_gives_the_snapshots(unpacked):
    run = subprocess.run([sys.executable, "-P", "-c", PACKED, str(unpacked), str(DEMO)],
                         cwd=unpacked, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr


def test_every_bill_has_its_page_and_answer():
    saved = json.loads((DEMO / "snapshots.json").read_text(encoding="utf-8"))["api"]
    bills = [v for url, v in saved.items() if "/bills/" in url]
    assert len(bills) == 8
    for bill in bills:
        for number in range(1, bill["pages"] + 1):
            assert (DEMO / "pages" / f"{bill['id']}-{number}.jpg").is_file()
