"""The slides, as HTML at 1920x960 (the caption strip below makes 1080). ``seek(n)`` shows build step n."""

from __future__ import annotations

import base64
import html
import io
from pathlib import Path

from PIL import Image

STYLE = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 1920px; height: 960px; overflow: hidden; background: #fff; color: #1e2024;
  font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }
body { padding: 70px 110px; position: relative; }
h1 { font-size: 84px; line-height: 1.1; letter-spacing: -1px; }
h2 { font-size: 60px; line-height: 1.15; }
.blue { color: #2346a0; } .soft { color: #5c6068; }
.small { font-size: 28px; color: #5c6068; }
.step { opacity: 0; transform: translateY(18px); }
.step.on { opacity: 1; transform: none; }
.box { border: 3px solid #e2e2df; border-radius: 16px; background: #fff; }
.ok { color: #17693a; background: #e6f3eb; border-color: #17693a; }
.check { color: #8a5200; background: #fdf3df; border-color: #b97b14; }
.none { color: #5c6068; background: #f5f5f4; border-color: #9aa0a8; }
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
            f"all for the purchase register.</p></div>{cards}"
            f"<p class='small' style='position:absolute;left:110px;bottom:40px;width:520px'>Every bill shown in this video is "
            f"synthetic, from our development set. No real business or person.</p>")
    style = (".card { position: absolute; } .card img { width: 420px; height: 490px; object-fit: cover; "
             "object-position: top; border: 1px solid #c8ccd2; box-shadow: 0 10px 30px rgba(0,0,0,.18); "
             "background: #fff; }")
    return page(body, style), len(bills)


def stakes(typed: str, filed: str, registrations: str) -> tuple[str, int]:
    """One wrong character between the register and GSTR-2B. Both numbers are made up."""
    def number(text: str) -> str:
        return "".join(f"<i class='{'' if a == b else 'bad'}'>{esc(a)}</i>" for a, b in zip(text, typed if text is filed else filed))

    body = f"""
<h1>One wrong digit is enough</h1>
<div class="grid step" data-step="1"><span>Typed into the register</span><b>{number(typed)}</b></div>
<div class="grid step" data-step="2"><span>In the GST records (GSTR-2B)</span><b>{number(filed)}</b></div>
<div class="step box check" data-step="3" style="display:inline-block;padding:26px 48px;margin-top:44px;font-size:52px;font-weight:700">
  &#10007; No match: the client's tax credit is in doubt</div>
<p class="step" data-step="4" style="margin-top:70px;font-size:46px"><b class="blue" style="font-size:76px">{esc(registrations)}</b>
  &nbsp;active GST registrations in India</p>
<p class="small" style="position:absolute;left:110px;bottom:34px">Made-up GST numbers. Registrations: GSTN, 30 June 2026.</p>"""
    style = (".grid { display: grid; grid-template-columns: 640px 1fr; align-items: center; margin-top: 48px; font-size: 42px; } "
             ".grid b { font: 600 74px ui-monospace, Menlo, monospace; letter-spacing: 4px; } i { font-style: normal; } "
             ".bad { color: #fff; background: #b3261e; border-radius: 8px; }")
    return page(body, style), 4


def gap(data: dict) -> tuple[str, int]:
    rows = [("Supplier", "Ganga Hardware"), ("Invoice no.", "KT/038"), ("Taxable value", "18,400.00"), ("Total", "21,172.00")]
    wrong = 3                     # 18,400 with 18% tax is 21,712: two digits are swapped
    lines = "".join(
        f"<div class='row'><span>{esc(a)}</span><b>{esc(b)}</b><em>looks fine</em>"
        + ("<u class='step' data-step='2'>should be 21,712.00</u>" if n == wrong else "") + "</div>"
        for n, (a, b) in enumerate(rows))
    body = f"""
<h1>AI reads fast.<br>It does not say when it is wrong.</h1>
<div class="box step" data-step="1" style="position:absolute;left:110px;top:330px;width:980px;padding:30px 44px">{lines}</div>
<div class="step" data-step="3" style="position:absolute;left:1180px;top:330px;width:640px">
  <div style="font-size:190px;font-weight:800;color:#b3261e;line-height:1">{esc(data['gap_show'])}</div>
  <p style="font-size:44px;margin-top:20px">of values wrong with no warning,<br>when one plain reading is trusted</p>
  <p class="small" style="margin-top:28px">Patram 1.5, one pass, everything accepted. {esc(data['what'])}.</p></div>
<p class="small" style="position:absolute;left:110px;bottom:34px">The bill on the left is an illustration.</p>"""
    style = (".row { display: grid; grid-template-columns: 270px 370px 1fr; font-size: 42px; padding: 22px 0; "
             "border-bottom: 2px solid #e2e2df; position: relative; align-items: center; } .row:last-child { border: 0; } "
             ".row span { color: #5c6068; } .row em { font-style: normal; color: #17693a; font-size: 34px; } "
             ".row u { position: absolute; left: 520px; right: 0; background: #fdf0ee; color: #b3261e; text-decoration: none; "
             "font-weight: 700; font-size: 34px; padding: 10px 16px; white-space: nowrap; text-align: center; border-radius: 8px; }")
    return page(body, style), 3


def what() -> tuple[str, int]:
    body = """
<div style="display:flex;flex-direction:column;align-items:center;text-align:center;padding-top:60px">
  <h1 style="font-size:170px;display:flex;align-items:center;gap:44px">
    <svg viewBox="4 2 24 28" width="138" height="161" fill="none" stroke="#6b1421" stroke-linecap="round" stroke-linejoin="round">
      <rect x="4" y="2" width="24" height="28" rx="4" fill="#f3d9b1" stroke="none"/><path d="M9 6v3M9 12v3M9 18v3M9 24v3" stroke-width="2"/>
      <path d="m15.5 16.5 3 3 5.5-6.5" stroke-width="2.75"/></svg>Bahi</h1>
  <h2 class="step" data-step="1" style="margin-top:20px">GST purchase bills, read by Patram 1.5</h2>
  <h2 class="step" data-step="2" style="margin-top:14px;color:#f3d9b1">on your own laptop. The bills stay there.</h2>
  <div style="display:flex;gap:40px;margin-top:100px;font-size:46px;font-weight:600">
    <div class="step box ok" data-step="3" style="padding:30px 56px">&#10003; Accept</div>
    <div class="step box check" data-step="4" style="padding:30px 56px">! Check</div>
    <div class="step box none" data-step="5" style="padding:30px 56px">Left blank</div>
  </div>
</div>"""
    # The app's own cover: red cloth with a line of stitching.
    style = ("html, body { background: #6b1421; color: #fff; } body::after { content: ''; position: absolute; left: 0; right: 0; bottom: 34px; "
             "height: 5px; background: repeating-linear-gradient(90deg, #f3d9b1 0 26px, transparent 26px 44px); opacity: .7; }")
    return page(body, style), 5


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
<div class="box step" data-step="4" style="position:absolute;left:1165px;top:190px;width:330px;height:460px;
  padding:26px 26px;border-color:#2346a0">
  <b class="blue" style="font-size:38px">Then tested</b>
  <ul><li>Readings agree?</li><li>Sums add up?</li><li>GSTIN check digit?</li><li>Right kind of tax?</li><li>Amount in words?</li></ul></div>
<div class="arrow step" data-step="5" style="left:1512px;top:385px">&#8594;</div>
<div style="position:absolute;left:1590px;top:225px;width:225px;font-size:40px;font-weight:700;text-align:center">
  <div class="box ok step out" data-step="5">Accept</div>
  <div class="box check step out" data-step="5">Review</div>
  <div class="box none step out" data-step="5">Abstain</div>
</div>
<div class="step" data-step="6" style="position:absolute;left:110px;top:725px;width:1700px;font-size:40px;
  padding:34px 44px;border-radius:16px;background:#edf1fb">
  <b class="blue">A workaround:</b> names and GSTINs are spelled out letter by letter
  <span style="font-family:ui-monospace,monospace;margin-left:24px;white-space:nowrap">{esc(spelled)}</span>
  <div class="soft" style="font-size:32px;margin-top:10px">Read in one go, rare names turn into likely ones.</div>
</div>"""
    style = (".read { padding: 24px 30px; margin-bottom: 26px; } .read b { display: block; font-size: 38px; } "
             ".read span { font-size: 29px; color: #5c6068; } .out { padding: 26px 0; margin-bottom: 26px; } "
             ".arrow { position: absolute; font-size: 70px; color: #2346a0; } "
             "ul { list-style: none; margin-top: 18px; } li { font-size: 31px; padding: 15px 0; white-space: nowrap; border-top: 2px solid #e2e2df; }")
    return page(body, style), 6


def draft_note(data: dict) -> str:
    if not data["draft"]:
        return ""
    return ("<div style='position:absolute;right:60px;top:30px;font-size:30px;font-weight:700' class='box check'>"
            "<div style='padding:8px 20px'>DRAFT: not the published results</div></div>")


def results(data: dict) -> tuple[str, int]:
    rows, bench = data["rows"], data["benchmark"]
    measures = [("Bills with every key field right", "critical", "higher is better"),
                ("Values wrong with no warning", "silent", "lower is better")]
    if bench:
        measures.append((f"The same, printed fields of {bench['documents']} public, synthetic GST invoices" if bench["name"] == "indian_gst"
                         else f"The same, on {bench['documents']} {bench['label']}", "public", "lower is better"))
    measures.append(("Values accepted without a person", "accepted", "higher is better"))
    order = [rows[1], rows[0], rows[2], rows[3]]        # one plain pass first, as it is spoken
    head = "".join(f"<th class='{'us' if r is rows[0] else ''}'>{esc(r['label'])}</th>" for r in order)
    lines = "".join(
        f"<tr class='step' data-step='{n}'><td>{esc(name)}<small>{esc(note)}</small></td>"
        + "".join(f"<td class='{'us' if r is rows[0] else ''}'>{esc(r[key])}</td>" for r in order) + "</tr>"
        for n, (name, key, note) in enumerate(measures, 1))
    official = (f" The same bills with the official weights on BharatGen's own vLLM server: silent errors {data['official']['bahi']}, "
                f"one plain pass {data['official']['single']}." if data.get("official") else "")
    body = f"""{draft_note(data)}
<h2>Tested once, after everything was frozen</h2>
<p class="small" style="margin-top:10px;font-size:32px">{esc(data['what'])}. First version of Bahi; Patram 1.5, a third-party 4-bit build, on a laptop.</p>
<table><tr><th></th>{head}</tr>{lines}</table>
<p class="step" data-step="{len(measures)}" style="font-size:31px;margin-top:26px;line-height:1.35">Our checks on a single pass let
{data['checked_silent']} through, but send {data['checked_clean']} of the clean bills to a person. {data['same_coverage']}{official}</p>"""
    style = ("body { padding-top: 48px; } table { border-collapse: separate; border-spacing: 0; margin-top: 26px; width: 1700px; table-layout: fixed; } "
             "th { font-size: 33px; padding: 14px 10px; width: 262px; vertical-align: bottom; } th:first-child { width: auto; } "
             "td { font-size: 52px; font-weight: 600; text-align: center; padding: 17px 10px; border-top: 2px solid #e2e2df; } "
             "td:first-child { text-align: left; font-size: 37px; font-weight: 500; padding-left: 0; } "
             "td small { display: block; font-size: 26px; color: #5c6068; font-weight: 400; } "
             ".us { background: #edf1fb; color: #2346a0; font-weight: 800; }")
    return page(body, style), len(measures)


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
    if (r := data.get("repair")) and r["after"] < r["before"]:
        items.append((f"{r['before']} \u2192 {r['after']}", f"silent errors on {r['bills']} new two-page bills, before and after our repair"))
    pad, gap = (44, 40) if len(items) <= 3 else (22, 22)
    cards = "".join(
        f"<div class='step box check' data-step='{i + 1}' style='display:grid;grid-template-columns:420px 1fr;"
        f"align-items:center;padding:{pad}px 50px;margin-top:{gap}px'><b style='font-size:60px'>{esc(a)}</b>"
        f"<span style='font-size:44px;color:#1e2024'>{esc(b)}</span></div>" for i, (a, b) in enumerate(items))
    return page(f"<style>body {{ padding-top: 50px; }}</style>{draft_note(data)}<h1>What still goes wrong</h1>"
                f"<div style='margin-top:{gap}px'>{cards}</div>"), len(items)


def close(url: str, demo: str, data: dict) -> tuple[str, int]:
    gains = [("A filled register", f"{data['rows'][0]['accepted']} of values accepted without a person"),
             ("A clear list to check", "doubtful values flagged, with the reason"),
             ("Papers stay in the office", "read on the laptop, no internet needed")]
    cards = "".join(f"<div class='box step card' data-step='{n}'><b>{esc(a)}</b><span>{esc(b)}</span></div>"
                    for n, (a, b) in enumerate(gains, 1))
    body = f"""
<h1><span class="blue">Bahi</span> reads the bills,<br>and shows you where to look</h1>
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:34px;margin-top:50px">{cards}</div>
<div class="step" data-step="4" style="margin-top:42px;font-size:38px">1,000 pages: about <b>&#8377;{data['rupees']:.0f}</b> of electricity on this laptop.
  <span class="soft">The laptop, listed at &#8377;{data['laptop']:.1f} lakh, is the real cost.</span></div>
<div class="step" data-step="5" style="margin-top:34px;display:flex;align-items:center;gap:34px;font-size:36px"><b>Open source</b>
  <span style="padding:18px 32px;border-radius:12px;background:#1e2024;color:#fff;font:600 36px ui-monospace,Menlo,monospace">uv run python -m bahi.eval --replay</span>
  <span class="soft">rebuilds every accuracy result</span></div>
<p class="blue step" data-step="6" style="font-size:46px;font-weight:700;margin-top:48px">{esc(url)}</p>
<p class="step" data-step="6" style="font-size:36px;margin-top:10px">Try the review screen: {esc(demo)}</p>"""
    style = ("body { padding-top: 56px; } .card { padding: 32px 34px; border-color: #2346a0; } .card b { display: block; font-size: 46px; color: #2346a0; } "
             ".card span { display: block; font-size: 31px; color: #5c6068; margin-top: 10px; }")
    return page(body, style), 6


def band(caption: str, left: str, right: str) -> str:
    """The strip under every frame, 1920x120."""
    style = ("html, body { height: 120px; background: #4a0c16; color: #fff; } body { padding: 0 34px; display: grid; "
             "grid-template-columns: 250px 1fr 250px; align-items: center; gap: 16px; } "
             "p { font-size: 40px; font-weight: 600; text-align: center; line-height: 1.2; } "
             "span { font-size: 22px; color: #f3d9b1; line-height: 1.3; } "
             ".tag { color: #ffd58a; font-weight: 700; text-align: right; }")
    return page(f"<span>{esc(left)}</span><p>{esc(caption)}</p><span class='tag'>{esc(right)}</span>", style)
