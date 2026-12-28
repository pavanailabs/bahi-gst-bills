"""Build the web demo in docs/demo/ from a library folder that holds one batch of read bills.

    uv run python -m docs.webdemo --data <library folder>

The demo is the app's own page and Python code, run in the browser with Pyodide. It reads no
bills: it shows the readings recorded in the batch. Everything in docs/demo/ is written here,
so change this file or the app, never the output.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import shutil
import tempfile
import tomllib
import zipfile
from pathlib import Path

from PIL import Image

from app.store import Library
from app.web import create_app

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "docs" / "demo"
URL = "https://github.com/pavanailabs/bahi-gst-bills"
PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/"    # Python 3.12, as in pyproject.toml
WHEELS = ("blinker", "click", "itsdangerous", "jinja2", "werkzeug", "flask")    # markupsafe comes with Pyodide
CODE = ("app/__init__.py", "app/web.py", "app/review.py", "app/export.py", "app/store.py",
        "bahi/__init__.py", "bahi/schemas.py", "bahi/normalise.py", "bahi/gstin.py", "bahi/pipeline.py",
        "bahi/verify/__init__.py", "bahi/verify/policy.py", "bahi/verify/rules.py", "bahi/verify/policy.json")
RECORDS = ("batch.json", "results.jsonl", "readings.jsonl")
LONG_SIDE = 1600
PRIVATE = re.compile(r"/(?:Users|home|private|var/folders)/|[A-Za-z]:\\\\Users|[\w.+-]+@[\w-]+\.[A-Za-z]{2,}")

# Takes the place of app/worker.py, which needs the model client and image packages.
WORKER = '''"""Stand-in for the reader in the web demo: no bill is ever read."""


class Worker:
    down = None

    def reading(self):
        return None

    def queued(self, batch_id, bill_id):
        return False

    def add(self, batch):
        pass

    def again(self, batch, bill):
        pass

    def resume(self):
        pass
'''

DEMO_JS = r'''"use strict";
// Web demo only. app.js is the app's own page code; this answers its requests.
// Saved answers until the first change, then the app's Python code in this browser.
(() => {
  const CONFIG = __CONFIG__;
  const FAILED = "The part of this demo that runs Python could not be loaded, so you can look around but not change anything.";
  const BOOT = `
import json, sys
sys.path.insert(0, "/demo/code")
from app.store import Library
from app.web import create_app
from app.worker import Worker

client = create_app(Library("/demo/library"), Worker()).test_client()

def handle(method, url, body, headers):
    got = client.open("/" + url, method=method, data=body, headers=json.loads(headers), buffered=True)
    return got.status_code, got.content_type, got.headers.get("Content-Disposition", ""), got.data
`;

  const realFetch = window.fetch.bind(window);
  const root = document.documentElement;
  let live = false;    // after the first change only Python knows the state
  let waiting = false;

  localStorage.removeItem("reviewer");    // so that a reload really starts again
  if (!location.hash) history.replaceState(null, "", `#${CONFIG.batch}`);

  async function load(url) {
    const response = await realFetch(url);
    if (!response.ok) throw new Error(`${url}: ${response.status}`);
    return response;
  }
  const snapshots = load("snapshots.json").then((r) => r.json());

  async function startPython() {
    await new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = `${CONFIG.pyodide}pyodide.js`;
      script.onload = resolve;
      script.onerror = () => reject(new Error("pyodide.js did not load"));
      document.head.append(script);
    });
    const py = await loadPyodide({ indexURL: CONFIG.pyodide });
    await py.loadPackage(["micropip", "markupsafe"], { messageCallback: () => {} });
    await py.pyimport("micropip").install.callKwargs(CONFIG.wheels, { deps: false });
    py.unpackArchive(await (await load("bahi.zip")).arrayBuffer(), "zip", { extractDir: "/demo" });
    py.runPython(BOOT);
    return py.globals.get("handle");
  }

  const python = Promise.race([startPython(),
    new Promise((_, reject) => setTimeout(() => reject(new Error("timed out")), 180000))]);
  python.then(() => (root.dataset.python = "ready"), (error) => {
    root.dataset.python = "failed";
    console.warn("Python did not start:", error);
    const note = document.createElement("strong");
    note.textContent = ` ${FAILED} Reload to try again.`;
    document.querySelector("#demo-banner").append(note);
  });

  function call(handle, method, url, body = "", headers = {}) {
    const result = handle(method, url, body, JSON.stringify(headers));
    const [status, type, disposition, data] = result.toJs();
    result.destroy();
    return { status, type, disposition, data };
  }

  const reply = (body, status, type = "application/json") =>
    new Response(body, { status, headers: { "Content-Type": type } });
  const refuse = (error, status) => reply(JSON.stringify({ error }), status);

  // Nothing may be clicked while a change waits for Python: its answer is shown
  // for the bill that was open when it was made.
  const notice = document.createElement("p");
  notice.id = "starting";
  notice.setAttribute("role", "status");
  notice.textContent = "Starting the app in your browser\u2026";
  notice.hidden = true;
  document.body.append(notice);

  function hold() {
    const focused = document.activeElement;
    const parts = document.querySelectorAll("body > header, body > main");
    waiting = true;
    parts.forEach((part) => (part.inert = true));
    notice.hidden = false;
    return () => {
      waiting = false;
      parts.forEach((part) => (part.inert = false));
      notice.hidden = true;
      focused?.focus();
    };
  }
  window.addEventListener("keydown", (e) => {
    if (waiting && e.altKey) { e.preventDefault(); e.stopImmediatePropagation(); }
  }, true);

  window.fetch = async (input, options = {}) => {
    if (typeof input !== "string" || !input.startsWith("api/")) return realFetch(input, options);
    const method = options.method || "GET";
    if (method === "GET" && !live) {
      const found = (await snapshots).api[input];
      return found ? reply(JSON.stringify(found), 200) : refuse("That is not in this demo.", 404);
    }
    if (method === "POST" && input === "api/batches") return refuse("Reading new bills needs the app on your own computer.", 400);
    const release = method === "POST" && root.dataset.python !== "ready" ? hold() : null;
    let handle;
    try {
      handle = await python;
    } catch {
      return refuse(FAILED, 503);
    } finally {
      release?.();
    }
    const got = call(handle, method, input, options.body, options.headers);
    if (method === "POST" && got.status < 400) live = true;
    return reply(got.data, got.status, got.type);
  };

  function save(blob, name) {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  }

  async function download(which) {
    if (live) {
      const got = call(await python, "GET", `api/batches/${CONFIG.batch}/export/${which}`);
      if (got.status !== 200) throw new Error(`export: ${got.status}`);
      save(new Blob([got.data], { type: "text/csv" }), /filename="?([^";]+)/.exec(got.disposition)[1]);
    } else {
      const file = (await snapshots).files[which];
      save(await (await load(file.path)).blob(), file.name);
    }
  }

  // The app puts the focus on the first open field. On a phone that would open the page half way down.
  const panel = document.querySelector("#panel");
  const atTop = new MutationObserver(() => {
    atTop.disconnect();
    setTimeout(() => {
      if (!matchMedia("(max-width: 900px)").matches) return;
      document.activeElement?.blur();
      window.scrollTo(0, 0);
    }, 50);
  });
  atTop.observe(panel, { childList: true });

  const DOWNLOADS = "#get-register, #get-lines";
  document.addEventListener("click", (e) => {
    const link = e.target.closest(DOWNLOADS);
    if (!link) return;
    e.preventDefault();
    download(link.id === "get-register" ? "register" : "lines");
  });
  // The addresses behind the links exist only inside this page.
  document.addEventListener("auxclick", (e) => { if (e.target.closest(DOWNLOADS)) e.preventDefault(); });
})();
'''

DEMO_CSS = r'''
/* --- web demo only ------------------------------------------------------ */
#demo-banner { display: flex; align-items: center; flex-wrap: wrap; gap: 2px 16px; flex: none; min-height: 36px; padding: 7px var(--gutter); background: var(--cloth-deep); color: var(--thread); font-size: 13px; }
#demo-banner a { margin-left: auto; padding: 2px 0; color: #fff; font-weight: 600; white-space: nowrap; text-underline-offset: 3px; }
#demo-banner a:focus-visible { outline-color: #fff; }
#demo-banner strong { flex-basis: 100%; color: #fff; }
#start .demo-note { margin-top: 16px; padding: 12px 14px; background: var(--check-back); border-radius: var(--round-big); }
.demo-note a { color: var(--pen); }
#new-batch[inert] { opacity: 0.5; }
#starting { position: fixed; left: 50%; top: 45%; z-index: 4; transform: translate(-50%, -50%); width: max-content; max-width: 90vw; padding: 14px 22px; border-radius: var(--round); background: var(--ink); color: #fff; box-shadow: var(--lift); }
@media (max-width: 900px) { #demo-banner a { margin-left: 0; } }
'''

BANNER = f'''<div id="demo-banner"><span>Web demo with recorded readings of made-up bills. No model runs here, and nothing you type leaves this page. Reload to start again.</span> <a href="{URL}">Get the real app</a></div>'''

# The page may load its own files, Pyodide and the pinned packages, and may send nothing anywhere else.
CSP = ("default-src 'self'; script-src 'self' https://cdn.jsdelivr.net 'wasm-unsafe-eval'; "
       "connect-src 'self' https://cdn.jsdelivr.net https://files.pythonhosted.org; "
       "img-src 'self' data:; form-action 'none'")


def replaced(text: str, old: str, new: str, times: int) -> str:
    """An exact replacement that fails loudly when the app has changed."""
    found = text.count(old)
    if found != times:
        raise ValueError(f"expected {times} of {old!r} in the app's page files, found {found}; update docs/webdemo.py")
    return text.replace(old, new)


def page_files() -> dict[str, str]:
    """index.html, app.js and style.css: the app's own, with relative addresses."""
    static = REPO / "app" / "static"
    html, js, css = ((static / name).read_text(encoding="utf-8") for name in ("index.html", "app.js", "style.css"))
    for old, new, times in (
        ("`/api/batches/${state.batch.id}`", "`api/batches/${state.batch.id}`", 1),
        ('"/api/batches"', '"api/batches"', 3),
        ('"/api/resume"', '"api/resume"', 1),
        ("img.src = `${base()}/bills/${bill.id}/pages/${state.page}`",
         "img.src = `pages/${bill.id}-${state.page}.jpg`", 1),
    ):
        js = replaced(js, old, new, times)
    for old, new in (
        ('<meta charset="utf-8">',
         f'<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="{CSP}">'),
        ("<title>Bahi: bills to purchase register</title>", "<title>Bahi web demo: bills to purchase register</title>"),
        ('href="/static/mark.svg"', 'href="mark.svg"'),
        ('href="/static/style.css"', 'href="style.css"'),
        ("<body>", f"<body>\n{BANNER}"),
        ("They are read on this laptop and stay on it.", "The real app reads them on your computer, and they stay there."),
        ('<form id="new-batch">',
         f'<p class="demo-note">This demo cannot read new bills: that needs <a href="{URL}">the app on your own '
         'computer</a>.</p>\n  <form id="new-batch" inert>'),
        ('<script src="/static/app.js"></script>',
         '<script src="demo.js"></script>\n<script src="app.js"></script>'),
    ):
        html = replaced(html, old, new, 1)
    for name, text in (("index.html", html), ("app.js", js), ("style.css", css)):
        if re.search(r"""["'`(]/(api|static|fonts)\b""", text):
            raise ValueError(f"an absolute address is left in {name}; update docs/webdemo.py")
    return {"index.html": html, "app.js": js, "style.css": css + DEMO_CSS}


def assets() -> dict[str, bytes]:
    """The mark and the fonts, with the fonts' licences, as the app serves them."""
    static = REPO / "app" / "static"
    return {path.relative_to(static).as_posix(): path.read_bytes()
            for path in [static / "mark.svg", *sorted((static / "fonts").iterdir())] if not path.name.startswith(".")}


def wheels() -> list[str]:
    """The versions the app itself is locked to."""
    locked = tomllib.loads((REPO / "uv.lock").read_text(encoding="utf-8"))["package"]
    urls = []
    for name in WHEELS:
        found = [w["url"] for p in locked if p["name"] == name for w in p["wheels"]
                 if w["url"].endswith("-py3-none-any.whl")]
        if len(found) != 1:
            raise ValueError(f"expected one pure wheel for {name} in uv.lock, found {len(found)}")
        urls += found
    return urls


def jpeg(path: Path) -> bytes:
    image = Image.open(path)
    if image.format == "JPEG" and max(image.size) <= LONG_SIDE:
        return path.read_bytes()
    image = image.convert("RGB")
    image.thumbnail((LONG_SIDE, LONG_SIDE), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    image.save(out, "JPEG", quality=82, optimize=True)
    return out.getvalue()


def packed(files: dict[str, bytes]) -> bytes:
    """A zip that comes out the same for the same input."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as zf:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            info.create_system, info.external_attr, info.compress_type = 3, 0o644 << 16, zipfile.ZIP_DEFLATED
            zf.writestr(info, files[name], compresslevel=9)
    return out.getvalue()


def as_json(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def check_private(name: str, data: bytes) -> None:
    if found := PRIVATE.search(data.decode("utf-8", errors="replace")):
        raise ValueError(f"{name} holds a local path or an e-mail address: {found[0]!r}")


def answers(library: Path, batch_id: str) -> tuple[dict, dict[str, tuple[str, bytes]]]:
    """What the app answers before any decision: the page's GETs and the two CSV files."""
    stand_in: dict = {}
    exec(WORKER, stand_in)
    client = create_app(Library(library), stand_in["Worker"]()).test_client()

    def get(url: str):
        response = client.get("/" + url, buffered=True)
        if response.status_code != 200:
            raise ValueError(f"{url} answered {response.status_code}")
        return response

    base = f"api/batches/{batch_id}"
    urls = ["api/batches", base, f"{base}/export"]
    urls += [f"{base}/bills/{bill['id']}" for bill in get(base).json["bills"]]
    api = {url: get(url).json for url in urls}
    csvs = {}
    for which in ("register", "lines"):
        response = get(f"{base}/export/{which}")
        csvs[which] = (response.headers["Content-Disposition"].split("filename=")[1].strip('"'), response.data)
    return api, csvs


def build(data: Path, out: Path) -> None:
    batches = Library(data).all()
    if len(batches) != 1:
        raise ValueError(f"the demo shows one batch; this library holds {len(batches)}")
    batch = batches[0]
    pages, records = {}, {name: (batch.folder / name).read_bytes() for name in RECORDS}
    for bill in batch.bills:
        found = batch.pages(bill["id"])
        if not found or bill["id"] not in batch.results():
            raise ValueError(f"bill {bill['id']} has not been read")
        pages |= {f"{path.stem}.jpg": jpeg(path) for path in found}

    # The Python side needs the page files only to count them, so they are packed empty.
    library = {f"library/{batch.id}/{name}": body for name, body in records.items()}
    library |= {f"library/{batch.id}/pages/{name}": b"" for name in pages}
    code = {f"code/{name}": (REPO / name).read_bytes() for name in CODE} | {"code/app/worker.py": WORKER.encode()}
    with tempfile.TemporaryDirectory() as tmp:    # exporting writes into the batch folder
        for name, body in library.items():
            (Path(tmp) / name).parent.mkdir(parents=True, exist_ok=True)
            (Path(tmp) / name).write_bytes(body)
        api, csvs = answers(Path(tmp) / "library", batch.id)

    config = {"batch": batch.id, "pyodide": PYODIDE, "wheels": wheels()}
    files = {name: text.encode() for name, text in page_files().items()}
    files["demo.js"] = replaced(DEMO_JS, "__CONFIG__", json.dumps(config, indent=2), 1).encode()
    files["snapshots.json"] = as_json(
        {"api": api, "files": {k: {"name": name, "path": f"export/{name.removeprefix(batch.id + '-')}"}
                               for k, (name, _) in csvs.items()}})
    files |= {f"export/{name.removeprefix(batch.id + '-')}": body for name, body in csvs.values()}
    for name, body in (files | code | library).items():
        check_private(name, body)
    files["bahi.zip"] = packed(code | library)
    files |= {f"pages/{name}": body for name, body in pages.items()} | assets()

    if out.exists() and any(out.iterdir()) and not (out / "snapshots.json").exists():
        raise ValueError(f"{out.name} is not empty and is not a demo folder")
    shutil.rmtree(out, ignore_errors=True)
    for name, body in files.items():
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_bytes(body)


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m docs.webdemo", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, required=True, help="library folder with one batch of read bills")
    args = parser.parse_args()
    build(args.data, OUT)
    (OUT.parent / ".nojekyll").touch()
    sizes = {p.relative_to(OUT).as_posix(): p.stat().st_size for p in sorted(OUT.rglob("*")) if p.is_file()}
    for name, size in sizes.items():
        print(f"{size:>9,}  {name}")
    print(f"{sum(sizes.values()):>9,}  total in docs/demo/")


if __name__ == "__main__":
    main()
