"""The slides, as HTML at 1920x960 (the caption strip below makes 1080). ``seek(n)`` shows build step n."""

from __future__ import annotations

import base64
import html
import io
from pathlib import Path

from PIL import Image

STYLE = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 1920px; height: 960px; overflow: hidden; background: #fff; color: #1c1f23;
  font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }
body { padding: 70px 110px; position: relative; }
h1 { font-size: 84px; line-height: 1.1; letter-spacing: -1px; }
h2 { font-size: 60px; line-height: 1.15; }
.blue { color: #1f4e9c; } .soft { color: #5b6169; }
.small { font-size: 28px; color: #5b6169; }
.step { opacity: 0; transform: translateY(18px); }
.step.on { opacity: 1; transform: none; }
.box { border: 3px solid #d9dce0; border-radius: 16px; background: #fff; }
.ok { color: #1d6b3a; background: #e8f3ec; border-color: #1d6b3a; }
.check { color: #8a5300; background: #fdf1dc; border-color: #c07a10; }
.none { color: #5b6169; background: #f4f5f6; border-color: #9aa0a8; }
"""

SEEK = """<script>
function seek(n) {
  for (const e of document.querySelectorAll('.step')) {
    const p = Math.max(0, Math.min(1, n - Number(e.dataset.step) + 1));
    e.style.opacity = p; e.style.transform = `translateY(${18 * (1 - p)}px)`;
  }
}
</script>"""


def esc(text) -> str:
    return html.escape(str(text))


def page(body: str, style: str = "") -> str:
    return f"<!doctype html><meta charset='utf-8'><style>{STYLE}{style}</style><body>{body}{SEEK}</body>"


def data_uri(path: Path, height: int = 900) -> str:
    image = Image.open(path).convert("RGB")
    image.thumbnail((height, height))
    buf = io.BytesIO()
    image.save(buf, "JPEG", quality=92)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def problem(bills: list[Path]) -> tuple[str, int]:
    places = [(690, 40, -4), (1075, 25, 3), (1440, 55, -2), (715, 420, 3), (1090, 445, -3), (1430, 415, 4)]
    cards = "".join(
        f"<div class='step card' data-step='{i + 1}' style='left:{x}px;top:{y}px'>"
        f"<img src='{data_uri(p)}' style='transform:rotate({r}deg)'></div>"
        for i, (p, (x, y, r)) in enumerate(zip(bills, places)))
    body = (f"<div style='position:absolute;left:110px;top:200px;width:560px'>"
            f"<h1>Month end.<br><span class='blue'>A pile of bills.</span></h1>"
            f"<p style='font-size:40px;margin-top:40px' class='soft'>Photos, photocopies, faded slips, "
            f"to be typed in by hand.</p></div>{cards}"
            f"<p class='small' style='position:absolute;left:110px;bottom:40px;width:520px'>Every bill shown in this video is "
            f"synthetic. No real business or person.</p>")
    style = (".card { position: absolute; } .card img { width: 420px; height: 490px; object-fit: cover; "
             "object-position: top; border: 1px solid #c8ccd2; box-shadow: 0 10px 30px rgba(0,0,0,.18); "
             "background: #fff; }")
    return page(body, style), len(bills)


def what() -> tuple[str, int]:
    body = """
<div style="display:flex;flex-direction:column;align-items:center;text-align:center;padding-top:60px">
  <h1 class="blue" style="font-size:170px">Bahi</h1>
  <h2 class="step" data-step="1" style="margin-top:20px">GST purchase bills, read by Patram 1.5</h2>
  <h2 class="step soft" data-step="2" style="margin-top:14px">on your own laptop. The bills stay there.</h2>
  <div style="display:flex;gap:40px;margin-top:100px;font-size:46px;font-weight:600">
    <div class="step box ok" data-step="3" style="padding:30px 56px">&#10003; Accept</div>
    <div class="step box check" data-step="4" style="padding:30px 56px">! Check</div>
    <div class="step box none" data-step="5" style="padding:30px 56px">Left blank</div>
  </div>
</div>"""
    return page(body), 5


def how(bill: Path, name: str) -> tuple[str, int]:
    spelled = " ".join("-".join(word) for word in name.split()[:2])
    body = f"""
<h2>How a bill is read</h2>
<img src="{data_uri(bill)}" style="position:absolute;left:110px;top:190px;width:330px;height:460px;
  object-fit:cover;object-position:top;border:2px solid #c8ccd2">
<div class="arrow step" data-step="1" style="left:465px;top:385px">&#8594;</div>
<div style="position:absolute;left:540px;top:190px;width:520px">
  <div class="box read step" data-step="1"><b>1. The whole page</b><span>all header fields, then the item table</span></div>
  <div class="box read step" data-step="2"><b>2. One question per field</b><span>on a zoomed part of the page</span></div>
  <div class="box read step" data-step="3"><b>3. Again, if they differ</b><span>a closer slice</span></div>
</div>
<div class="arrow step" data-step="4" style="left:1090px;top:385px">&#8594;</div>
<div class="box step" data-step="4" style="position:absolute;left:1165px;top:310px;width:300px;height:220px;
  padding:34px 24px;text-align:center;border-color:#1f4e9c;font-size:42px;font-weight:700;color:#1f4e9c">
  GST rules<br>and<br>arithmetic</div>
<div class="arrow step" data-step="5" style="left:1488px;top:385px">&#8594;</div>
<div style="position:absolute;left:1560px;top:225px;width:250px;font-size:42px;font-weight:700;text-align:center">
  <div class="box ok step out" data-step="5">Accept</div>
  <div class="box check step out" data-step="5">Review</div>
  <div class="box none step out" data-step="5">Abstain</div>
</div>
<div class="step" data-step="6" style="position:absolute;left:110px;top:725px;width:1700px;font-size:40px;
  padding:34px 44px;border-radius:16px;background:#edf2fb">
  <b class="blue">A workaround:</b> names and GSTINs are spelled out letter by letter
  <span style="font-family:ui-monospace,monospace;margin-left:24px;white-space:nowrap">{esc(spelled)}</span>
  <div class="soft" style="font-size:32px;margin-top:10px">Read in one go, rare names turn into likely ones.</div>
</div>"""
    style = (".read { padding: 24px 30px; margin-bottom: 26px; } .read b { display: block; font-size: 38px; } "
             ".read span { font-size: 29px; color: #5b6169; } .out { padding: 26px 0; margin-bottom: 26px; } "
             ".arrow { position: absolute; font-size: 70px; color: #1f4e9c; }")
    return page(body, style), 6


def draft_note(data: dict) -> str:
    if not data["draft"]:
        return ""
    return ("<div style='position:absolute;right:60px;top:30px;font-size:30px;font-weight:700' class='box check'>"
            "<div style='padding:8px 20px'>DRAFT: not the published results</div></div>")


def results(data: dict) -> tuple[str, int]:
    rows = data["rows"]
    top = max(float(r["silent"].rstrip("%")) for r in rows) or 1.0
    bars = ""
    for i, r in enumerate(rows):
        value = float(r["silent"].rstrip("%"))
        colour = "#1f4e9c" if i == 0 else "#9aa0a8"
        bars += (f"<div class='step' data-step='{i + 1}' style='display:grid;grid-template-columns:480px 1fr;"
                 f"align-items:center;margin-bottom:12px;font-size:42px'>"
                 f"<div style='font-weight:{700 if i == 0 else 400}'>{esc(r['label'])}</div>"
                 f"<div style='display:flex;align-items:center;gap:20px'><div style='height:54px;border-radius:6px;"
                 f"background:{colour};width:{max(6, 1050 * value / top):.0f}px'></div><b>{esc(r['silent'])}</b></div>"
                 f"</div>")
    table = "".join(
        f"<tr style='font-weight:{700 if i == 0 else 400}'><td>{esc(r['label'])}</td><td>{esc(r['accepted'])}</td>"
        f"<td>{esc(r['alone'])}</td><td>{esc(r['alone_wrong'])}</td><td>{esc(r['items'])}</td></tr>" for i, r in enumerate(rows))
    bench = data["benchmark"]
    if bench:
        line = (f"{esc(bench['label'][0].upper() + bench['label'][1:])}, {esc(bench['documents'])} documents. Fields read "
                f"correctly: Bahi {esc(bench['bahi'])}, one pass {esc(bench['single'])}. Wrong without a flag: "
                f"{esc(bench['silent'])} against {esc(bench['silent_single'])}.")
    else:
        line = "Public benchmark results: not run yet."
    body = f"""{draft_note(data)}
<style>body {{ padding-top: 40px; }}</style>
<h2>Wrong values that got through without a flag</h2>
<p class="small" style="margin:8px 0 20px;font-size:34px">Share of all header fields. Lower is better. {esc(data['what'])}.</p>
{bars}
<table class="step" data-step="5"><tr class="head"><td></td><td>Fields accepted</td><td>Bills cleared alone</td><td>of these, with an error</td><td>Item lines right (F1)</td></tr>
{table}</table>
<p class="step" data-step="6" style="font-size:30px;margin-top:16px;line-height:1.3">{data['same_coverage']}</p>
<p class="step" data-step="6" style="font-size:30px;margin-top:8px;line-height:1.3">{line}</p>"""
    style = ("table { border-collapse: collapse; font-size: 38px; margin-top: 8px; width: 1700px; } "
             "td { padding: 5px 18px; border-bottom: 2px solid #d9dce0; } .head td { color: #5b6169; font-size: 32px; }")
    return page(body, style), 6


def failures(data: dict) -> tuple[str, int]:
    items = [(f"{data['clean_sent']} of {data['clean']}", "bills with nothing wrong were still sent to a person")]
    if data["names"]:
        items.append(("Names", "a letter in a business name is still sometimes misread"))
    if data["tables_wrong"]:
        items.append((data["tables"], "accepted item tables had an error"))
    if data["missed"]:
        items.append((f"{data['missed']} of {data['planted']}", "problems we planted on bills were missed"))
    if data["accepted_wrong"]:
        late = f", {data['late']} of them on two-page bills with the total on page two" if data["late"] else ""
        items.append((f"{data['accepted_wrong']} of {data['fields']}", f"wrong values were accepted{late}"))
    else:
        items.append((f"{data['wrong']} of {data['fields']}",
                      "fields wrong without a flag here. That is a measurement, not a promise."))
    pad, gap = (44, 40) if len(items) <= 3 else (22, 22)
    cards = "".join(
        f"<div class='step box check' data-step='{i + 1}' style='display:grid;grid-template-columns:420px 1fr;"
        f"align-items:center;padding:{pad}px 50px;margin-top:{gap}px'><b style='font-size:60px'>{esc(a)}</b>"
        f"<span style='font-size:44px;color:#1c1f23'>{esc(b)}</span></div>" for i, (a, b) in enumerate(items))
    return page(f"<style>body {{ padding-top: 50px; }}</style>{draft_note(data)}<h1>What still goes wrong</h1>"
                f"<div style='margin-top:{gap}px'>{cards}</div>"), len(items)


def close(url: str) -> tuple[str, int]:
    body = f"""
<div style="padding-top:110px;text-align:center">
  <h1>Rebuild every accuracy figure</h1>
  <div class="step" data-step="1" style="display:inline-block;margin-top:80px;padding:44px 70px;border-radius:18px;
    background:#1c1f23;color:#fff;font:600 58px ui-monospace,Menlo,monospace">uv run python -m bahi.eval --replay</div>
  <p class="step soft" data-step="2" style="font-size:42px;margin-top:50px">From the recorded model outputs. No GPU needed.</p>
  <p class="blue" style="font-size:52px;font-weight:700;margin-top:90px">{esc(url)}</p>
</div>"""
    return page(body), 2


def band(caption: str, left: str, right: str) -> str:
    """The strip under every frame, 1920x120."""
    style = ("html, body { height: 120px; background: #1c1f23; color: #fff; } body { padding: 0 34px; display: grid; "
             "grid-template-columns: 250px 1fr 250px; align-items: center; gap: 16px; } "
             "p { font-size: 40px; font-weight: 600; text-align: center; line-height: 1.2; } "
             "span { font-size: 22px; color: #c9ced6; line-height: 1.3; } "
             ".tag { color: #ffd58a; font-weight: 700; text-align: right; }")
    return page(f"<span>{esc(left)}</span><p>{esc(caption)}</p><span class='tag'>{esc(right)}</span>", style)
