import io

import pytest
from PIL import Image

from bahi.pipeline import accept_everything, load_pages, one_pass
from bahi.schemas import CallInfo, Extraction, LinesReading, Reading, Reason, State, Status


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


def test_text_that_is_no_value_is_not_accepted_as_a_blank():
    e = Extraction("d", "dev", "m", {"invoice_total": [Reading("p1", State.PRESENT, "see over", None)]})
    field = accept_everything(e, "patram_single_pass").fields["invoice_total"]
    assert (field.status, field.value, field.raw) == (Status.ABSTAIN, None, "see over")


def test_one_pass_knows_only_what_that_pass_asked():
    e = Extraction("d", "dev", "m", {"igst": [Reading("p1", State.PRESENT, "5", 500), Reading("p2", State.PRESENT, "6", 600)]},
                   [LinesReading("p1", []), LinesReading("p3", [])], [Reason.INJECTION_SUSPECTED],
                   ["p1: answer cut off at 9 tokens", "p2.instructions: call failed"],
                   [CallInfo(p, 1.0, 0, 0, "stop", False) for p in ("p1", "p1.lines", "p2.igst", "p3.lines")])
    first = one_pass(e)
    assert [r.value for r in first.readings["igst"]] == [500] and [x.pass_id for x in first.lines] == ["p1"]
    assert first.notices == [] and first.errors == ["p1: answer cut off at 9 tokens"]
    assert [c.pass_id for c in first.calls] == ["p1", "p1.lines"]
    assert len(e.readings["igst"]) == 2 and len(e.calls) == 4          # the full extraction is left alone


def test_an_iphone_photo_opens_the_right_way_up(tmp_path):
    import io

    from PIL import Image
    from pillow_heif import from_pillow

    from bahi.pipeline import load_pages

    path = tmp_path / "IMG_0001.HEIC"
    from_pillow(Image.new("RGB", (320, 480), "white")).save(path)
    pages = load_pages(path)
    assert len(pages) == 1 and Image.open(io.BytesIO(pages[0])).size == (320, 480)
