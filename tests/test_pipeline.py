import io

import pytest
from PIL import Image

from bahi.pipeline import accept_everything, load_pages
from bahi.schemas import Extraction, Reading, State, Status


def test_sideways_photo_is_turned_upright(tmp_path):
    im = Image.new("RGB", (40, 20), "white")
    exif = Image.Exif()
    exif[0x0112] = 6
    im.save(tmp_path / "a.jpg", exif=exif)
    page, = load_pages(tmp_path / "a.jpg")
    assert Image.open(io.BytesIO(page)).size == (20, 40)


def test_upright_file_is_untouched(tmp_path):
    Image.new("RGB", (40, 20)).save(tmp_path / "a.png")
    assert load_pages(tmp_path / "a.png") == [(tmp_path / "a.png").read_bytes()]


def test_every_tiff_page_is_read_and_long_files_are_refused(tmp_path):
    pages = [Image.new("RGB", (30, 40), c) for c in ("red", "green", "blue", "white")]
    pages[0].save(tmp_path / "two.tif", save_all=True, append_images=pages[1:2])
    pages[0].save(tmp_path / "four.tif", save_all=True, append_images=pages[1:])
    assert len(load_pages(tmp_path / "two.tif")) == 2
    with pytest.raises(ValueError):
        load_pages(tmp_path / "four.tif")
    (tmp_path / "x.txt").write_text("hi")
    with pytest.raises(ValueError):
        load_pages(tmp_path / "x.txt")


def test_baseline_keeps_the_models_own_abstention():
    e = Extraction("d", "dev", "m", {"igst": [Reading("p1", State.ABSENT)], "cgst": [Reading("p1", State.UNREADABLE)]})
    r = accept_everything(e, "patram_single_pass")
    assert r.fields["igst"].status == Status.ACCEPT and r.fields["cgst"].status == Status.ABSTAIN
