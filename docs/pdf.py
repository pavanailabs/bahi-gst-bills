"""Print docs/writeup.md as docs/writeup.pdf, at most two pages of A4.

    uv run --extra gen --with markdown==3.10 python -m docs.pdf

Needs Google Chrome. Refuses a write-up with an unfilled number or a third page.
"""

from __future__ import annotations

import base64
import re
import sys
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
LIMIT = 2
STYLE = """
@page { size: A4; margin: 13mm 15mm 12mm }
body { font: 9.4pt/1.36 "Helvetica Neue", Arial, sans-serif; color: #1a1a1a; margin: 0 }
h1 { font-size: 15pt; margin: 0 0 2pt; color: #1f4e9e }
h2 { font-size: 11pt; margin: 8pt 0 2pt; color: #1f4e9e; break-after: avoid }
p, ul, ol { margin: 0 0 4.5pt } ul, ol { padding-left: 14pt } li { margin-bottom: 1.5pt }
table { border-collapse: collapse; width: 100%; font-size: 8pt; line-height: 1.25; margin: 3pt 0 6pt; break-inside: avoid }
th, td { border-bottom: .5pt solid #bbb; padding: 2pt 4pt; text-align: left; vertical-align: top }
th { border-bottom: 1pt solid #1f4e9e } tr.ours td { font-weight: 600 }
img { float: right; width: 84mm; margin: 0 0 4pt 10pt }
code { font: 8.4pt Menlo, monospace }
"""


def _inline(m: re.Match) -> str:
    """The page is printed from a string, so it cannot reach files next to the write-up."""
    return f'src="data:image/png;base64,{base64.b64encode((HERE / m[1]).read_bytes()).decode()}"'


def main() -> int:
    draft = "--draft" in sys.argv[1:]
    text = (HERE / "writeup.md").read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text)
    if not draft and (left := re.findall(r"TBD|<repository-url>|TO-WRITE", text)):
        print(f"Not printed: the write-up still holds {sorted(set(left))}. Use --draft to print it anyway.", file=sys.stderr)
        return 1
    html = f"<!doctype html><meta charset=utf-8><title>Bahi</title><style>{STYLE}</style>" + markdown.markdown(
        text, extensions=["tables", "sane_lists"])
    html = html.replace("<tr>\n<td>Bahi", '<tr class="ours">\n<td>Bahi')
    html = re.sub(r'<a href="(?!https?:)[^"]*">(.*?)</a>', r"\1", html)      # a relative link leads nowhere from a PDF
    html = re.sub(r'src="([^":]+\.png)"', _inline, html)
    out = HERE / ("writeup-draft.pdf" if draft else "writeup.pdf")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.set_content(html)
        page.pdf(path=out, prefer_css_page_size=True)
        browser.close()
    pages = len(re.findall(rb"/Type\s*/Page\b", out.read_bytes()))
    print(f"{out.relative_to(HERE.parent)}: {pages} pages")
    return 0 if pages <= LIMIT else 1


if __name__ == "__main__":
    sys.exit(main())
