"use strict";
// Web demo only. app.js is the app's own page code; this answers its requests.
// Saved answers until the first change, then the app's Python code in this browser.
(() => {
  const CONFIG = {
  "batch": "client-a-october-c8fe48",
  "pyodide": "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/",
  "wheels": [
    "https://files.pythonhosted.org/packages/10/cb/f2ad4230dc2eb1a74edf38f1a38b9b52277f75bef262d8908e60d957e13c/blinker-1.9.0-py3-none-any.whl",
    "https://files.pythonhosted.org/packages/31/7d/164b7ffc8624fe9efb4221bf9af485d5c1e41b9ae118045d2b6dc5457d8b/click-8.5.1-py3-none-any.whl",
    "https://files.pythonhosted.org/packages/04/96/92447566d16df59b2a776c0fb82dbc4d9e07cd95062562af01e408583fc4/itsdangerous-2.2.0-py3-none-any.whl",
    "https://files.pythonhosted.org/packages/62/a1/3d680cbfd5f4b8f15abc1d571870c5fc3e594bb582bc3b64ea099db13e56/jinja2-3.1.6-py3-none-any.whl",
    "https://files.pythonhosted.org/packages/a1/38/df03f564f43cec2684823f3cccae1a652ee7face1cbaa76fb223096e64d7/werkzeug-3.1.9-py3-none-any.whl",
    "https://files.pythonhosted.org/packages/7f/9c/34f6962f9b9e9c71f6e5ed806e0d0ff03c9d1b0b2340088a0cf4bce09b18/flask-3.1.3-py3-none-any.whl"
  ]
};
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
      document.querySelector("#review").scrollTop = 0;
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
