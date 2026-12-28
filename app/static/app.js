"use strict";
// Text that came from a bill or a file name is only ever set with textContent or
// as an input value, never as HTML.

const $ = (selector) => document.querySelector(selector);
const state = { batch: null, billId: null, bill: null, page: 1, tab: "review", chosen: [], demo: false };

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key in node) node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.filter((c) => c !== null && c !== false && c !== undefined));
  return node;
}

const SVG = "http://www.w3.org/2000/svg";
function icon(name, tone = "") {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("class", `icon ${tone}`);
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(SVG, "use");
  use.setAttribute("href", `#i-${name}`);
  svg.append(use);
  // The list is built again every second while a bill is read; this keeps the turn even.
  if (name === "read") { svg.classList.add("spin"); svg.style.animationDelay = `-${Math.round(performance.now() % 1000)}ms`; }
  return svg;
}

const note = (name, text, tone = "", ...more) =>
  el("div", { className: `note ${tone}` }, icon(name), el("p", { textContent: text }), ...more);
// GSTINs inside a sentence, in the face that tells 0 from O, so that two readings can be compared.
const sentence = (text) => el("span", {}, ...text.split(/(\b[0-9A-Z]{8,}\b)/).map((part, i) =>
  (i % 2 ? el("code", { textContent: part }) : part)));
const rupees = (text) => (/^-?[\d,]+\.\d\d$/.test(text || "") ? `\u20b9${text}` : text || "");
const count = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

async function api(path, options = {}) {
  if (options.method === "POST") options.headers = { "X-Bahi": "1", ...options.headers };
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `The app answered ${response.status}.`);
  return data;
}

const base = () => `/api/batches/${state.batch.id}`;

let toastTimer;
function toast(message) {
  $("#toast").textContent = message;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ($("#toast").textContent = ""), 3500);
}

// --- start screen ------------------------------------------------------------

function choose(files) {
  state.chosen = [...files].filter((f) => !f.name.startsWith("."));
  $("#chosen").textContent = state.chosen.length
    ? `${count(state.chosen.length, "file")} chosen` : "No files chosen";
}

async function showStart() {
  const data = await api("/api/batches");
  state.demo = data.demo;
  $("#demo").hidden = !data.demo;
  $("#earlier-title").hidden = !data.batches.length;
  $("#earlier").replaceChildren(...data.batches.map((b) =>
    el("li", {}, el("a", { href: `#${b.id}` }, el("span", { textContent: b.name }),
      el("span", { className: "state", textContent: `${count(b.bills, "bill")}, ${b.created.slice(0, 10)}` })))));
  show("start");
  $("#name").focus();
}

$("#files").addEventListener("change", (e) => choose(e.target.files));
$("#folder").addEventListener("change", (e) => choose(e.target.files));
for (const type of ["dragover", "dragleave", "drop"]) {
  $("#drop").addEventListener(type, (e) => {
    e.preventDefault();
    $("#drop").classList.toggle("over", type === "dragover");
    if (type === "drop") choose(e.dataTransfer.files);
  });
}
// A file dropped beside the box must not navigate away from the app.
for (const type of ["dragover", "drop"]) window.addEventListener(type, (e) => e.preventDefault());

$("#new-batch").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("#start-error").textContent = "";
  if (!state.chosen.length) return ($("#start-error").textContent = "Choose at least one bill.");
  const form = new FormData();
  form.append("name", $("#name").value);
  for (const file of state.chosen) form.append("files", file);
  const button = e.submitter;
  button.disabled = true;
  try {
    const made = await api("/api/batches", { method: "POST", body: form });
    if (made.skipped.length) toast(`Left aside, not an image or PDF: ${made.skipped.join(", ")}`);
    choose([]);
    e.target.reset();
    location.hash = made.id;
  } catch (error) {
    $("#start-error").textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

// --- screens and polling -----------------------------------------------------

function show(screen) {
  for (const id of ["start", "review", "export"]) $(`#${id}`).hidden = id !== screen;
  $("#tabs").hidden = screen === "start";
  if (screen === "start") { $("#batch-name").textContent = ""; $("#alert").hidden = true; }
  $("#tab-review").toggleAttribute("aria-current", screen === "review");
  $("#tab-export").toggleAttribute("aria-current", screen === "export");
  for (const id of ["review", "export"]) if (screen === id) $(`#tab-${id}`).setAttribute("aria-current", "page");
}

async function route() {
  const [id, tab] = location.hash.slice(1).split("/");
  if (!id) { state.batch = null; return showStart(); }
  if (!state.batch || state.batch.id !== id) Object.assign(state, { batch: { id }, billId: null, bill: null });
  state.tab = tab === "export" ? "export" : "review";
  try {
    await refresh();
  } catch (error) {
    location.hash = "";
    return toast("That batch could not be opened.");
  }
  show(state.tab);
  if (state.tab === "export") await showExport();
  else { fit(); focusNext(); }
}

async function refresh() {
  state.batch = await api(base());
  const { batch } = state;
  $("#batch-name").textContent = batch.name;
  $("#alert").hidden = !batch.server_down;
  $("#alert span").textContent = batch.server_down || "";
  renderList();
  const current = batch.bills.find((b) => b.id === state.billId);
  if (!current) {
    const next = batch.bills.find((b) => b.outstanding) || batch.bills.find((b) => b.state === "read") || batch.bills[0];
    await openBill(next.id);
  } else if (current.state === "read" && !state.bill.read) {
    await openBill(current.id);    // it was being waited for
  }
}

// tone, icon, words
function describe(bill) {
  if (bill.state === "waiting") return ["", "wait", "Waiting"];
  if (bill.state === "reading") return ["now", "read", `Reading, ${bill.seconds} s`];
  if (bill.status === "left out") return ["", "out", "Left out"];
  if (bill.failed && bill.outstanding) return ["bad", "alert", "Could not be read"];
  if (bill.outstanding) return ["check", "doubt", `${bill.outstanding} to check`];
  return ["ok", "check", bill.status === "accepted" ? "Accepted" : "Reviewed"];
}

function renderList() {
  const { bills } = state.batch;
  const read = bills.filter((b) => b.state === "read");
  const reading = bills.find((b) => b.state === "reading");
  const toCheck = read.filter((b) => b.outstanding).length;
  $("#progress h2").textContent = `${read.length} of ${bills.length} read`;
  $("#progress .sub").textContent = (toCheck ? `${count(toCheck, "bill")} to check` : read.length < bills.length ? "Nothing to check yet" : "Nothing to check") +
    (reading ? `, reading for ${reading.seconds} s` : "") +
    (state.batch.other_batch_reading ? ". Another batch is being read first." : "");
  const segments = $("#segments");
  segments.className = bills.length > 60 ? "many" : "";
  segments.setAttribute("aria-label", `${read.length - toCheck} of ${bills.length} bills need nothing more`);
  segments.replaceChildren(...bills.map((bill) => el("i", { className: describe(bill)[0] })));
  const focused = document.activeElement?.dataset?.bill;
  $("#bills").replaceChildren(...bills.map((bill) => {
    const [tone, shape, text] = describe(bill);
    const button = el("button", { "data-bill": bill.id, title: bill.filename, onclick: () => openBill(bill.id).then(focusNext) },
      icon(shape, tone), el("span", { className: "title", textContent: bill.supplier || bill.filename }),
      el("span", { className: `state ${tone}` }, text, bill.duplicate && el("span", { className: "twin", textContent: ", duplicate?" })),
      el("span", { className: "num", textContent: rupees(bill.total) }));
    if (bill.id === state.billId) button.setAttribute("aria-current", "true");
    return el("li", {}, button);
  }));
  if (focused) $(`[data-bill="${focused}"]`)?.focus();
}

async function openBill(id) {
  state.billId = id;
  state.bill = await api(`${base()}/bills/${id}`);
  state.page = 1;
  renderList();
  renderPage();
  renderPanel();
  $(`[data-bill="${id}"]`)?.scrollIntoView({ block: "nearest", inline: "nearest" });
}

// --- page image --------------------------------------------------------------

const MARGIN = 20;    // desk left around the page
const view = { scale: 1, x: 0, y: 0 };
const img = $("#page");
const stage = $("#stage");

function place() {
  img.style.transform = `translate(${view.x}px, ${view.y}px) scale(${view.scale})`;
}

function fit() {
  if (!img.naturalWidth || !stage.clientWidth) return;
  Object.assign(view, { scale: (stage.clientWidth - 2 * MARGIN) / img.naturalWidth, x: MARGIN, y: MARGIN });
  place();
}

function zoom(factor, cx = stage.clientWidth / 2, cy = stage.clientHeight / 2) {
  const scale = Math.min(6, Math.max(0.1, view.scale * factor));
  view.x = cx - (cx - view.x) * (scale / view.scale);
  view.y = cy - (cy - view.y) * (scale / view.scale);
  view.scale = scale;
  place();
}

function renderPage() {
  const { bill } = state;
  img.hidden = !bill.pages;
  $("#file").textContent = bill.filename;
  $("#page-count").textContent = bill.read
    ? `${count(bill.pages, "page")}, read in ${bill.seconds} s` : "Not read yet";
  if (bill.pages) img.src = `${base()}/bills/${bill.id}/pages/${state.page}`;
  $("#pages").replaceChildren(...(bill.pages > 1 ? Array.from({ length: bill.pages }, (_, i) => {
    const button = el("button", { textContent: `Page ${i + 1}`, onclick: () => { state.page = i + 1; renderPage(); } });
    if (state.page === i + 1) button.setAttribute("aria-current", "true");
    return button;
  }) : []));
}

img.addEventListener("load", fit);
window.addEventListener("resize", fit);
$("#zoom-in").addEventListener("click", () => zoom(1.25));
$("#zoom-out").addEventListener("click", () => zoom(0.8));
$("#zoom-fit").addEventListener("click", fit);
stage.addEventListener("wheel", (e) => {
  e.preventDefault();
  const box = stage.getBoundingClientRect();
  if (e.ctrlKey || e.metaKey) zoom(Math.exp(-e.deltaY / 200), e.clientX - box.left, e.clientY - box.top);
  else { view.x -= e.deltaX; view.y -= e.deltaY; place(); }
}, { passive: false });
stage.addEventListener("pointerdown", (e) => stage.setPointerCapture(e.pointerId));
stage.addEventListener("pointermove", (e) => {
  if (!stage.hasPointerCapture(e.pointerId)) return;
  view.x += e.movementX;
  view.y += e.movementY;
  place();
});
stage.addEventListener("keydown", (e) => {
  const moves = { ArrowLeft: [60, 0], ArrowRight: [-60, 0], ArrowUp: [0, 60], ArrowDown: [0, -60] };
  if (e.altKey) return;
  if (moves[e.key]) { view.x += moves[e.key][0]; view.y += moves[e.key][1]; place(); }
  else if (e.key === "+" || e.key === "=") zoom(1.25);
  else if (e.key === "-") zoom(0.8);
  else return;
  e.preventDefault();
});

// --- the fields that need a person --------------------------------------------

async function decide(target, action, value) {
  const bill = state.bill;
  try {
    state.bill = await api(`${base()}/bills/${bill.id}/decide`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target, action, value, by: $("#reviewer").value }),
    });
  } catch (error) {
    toast(error.message);
    return false;
  }
  renderPanel();
  await refresh();
  return true;
}

async function reread(id) {
  await api(`${base()}/bills/${id}/reread`, { method: "POST" });
  state.bill = { ...state.bill, read: false };    // reloaded when the new result arrives
  renderPanel();
  await refresh();
}

// Move on after a decision: the next open item here, else the next bill that has one.
async function advance(after = "") {
  if (state.bill.outstanding) {
    if (!after.startsWith("field:")) return focusNext();
    // Stay with the fields; going back to "Correct it" would loop.
    if ($("#panel .field [data-open]")) return focusOn($("#panel .field [data-open]"));
    const waive = $("#panel [data-waive]");
    if (!waive) return focusNext();
    toast("The warning at the top still needs a decision.");
    return focusOn(waive);
  }
  const { bills } = state.batch;
  const at = bills.findIndex((b) => b.id === state.billId);
  const next = [...bills.slice(at + 1), ...bills.slice(0, at)].find((b) => b.outstanding);
  if (next) {
    toast(`${state.bill.filename} is done.`);
    await openBill(next.id);
    focusNext();
  } else {
    const waiting = bills.some((b) => b.state !== "read");
    toast(waiting ? "Everything read so far is checked." : "All bills are checked. Press Enter to export.");
    (waiting ? $("#tab-review") : $("#tab-export")).focus();
  }
}

const act = (target, action, value) => decide(target, action, value).then((ok) => ok && advance(target));

function focusNext() {
  focusOn($("#panel [data-open]"));
}

function focusOn(target) {
  if (!target) return;
  target.focus();
  if (target.select) target.select();
  target.closest(".card, .field, .block")?.scrollIntoView({ block: "nearest" });
}

function focusField(name) {
  const input = $(`#panel [data-field="${name}"]`);
  if (!input) return;
  input.closest("details")?.setAttribute("open", "");
  input.focus();
  input.select();
}

function problemCard(problem, at, all) {
  const first = all.findIndex((p) => p.open) === at;
  const card = el("div", { className: `card ${problem.open ? "" : "settled"}` },
    icon(problem.open ? "alert" : "check"), el("p", { textContent: problem.text }));
  const actions = el("div", { className: "actions" });
  const target = `problem:${problem.reason}`;
  if (problem.open) {
    const correct = el("button", { textContent: "Correct it", className: first ? "primary" : "", onclick: () => focusField(problem.fields[0] || state.bill.fields.find((f) => f.open)?.name || "doc_type") });
    correct.dataset.open = "";    // focused first: Enter must not wave a problem through
    actions.append(correct,
      el("button", { textContent: "Use as printed", "data-waive": "", onclick: () => act(target, "as_printed") }),
      el("button", { textContent: "Leave bill out", onclick: () => act("out", "confirm") }));
  } else if (problem.decision) {
    actions.append(el("span", { textContent: "Using it as printed." }),
      el("button", { textContent: "Undo", className: "quiet", onclick: () => decide(target, "undo").then(focusNext) }));
  } else {
    actions.append(el("span", { textContent: "Corrected." }));
  }
  card.append(actions);
  return card;
}

const DECIDED = { confirm: "Confirmed", set: "Corrected", absent: "Marked as not on the bill" };

const CODES = new Set(["supplier_gstin", "buyer_gstin", "invoice_number"]);    // set in a face that tells 0 from O

function fieldRow(field, shared = "", settled = false) {
  const target = `field:${field.name}`;
  const long = field.name === "amount_in_words";    // has to be read to its end
  const input = el(long ? "textarea" : "input", {
    id: `f-${field.name}`, value: field.text, className: field.amount ? "num" : CODES.has(field.name) ? "code" : "", autocomplete: "off",
    spellcheck: false, placeholder: field.status === "abstain" ? "Type the value" : "Not on the bill", title: field.text,
  });
  if (long) input.rows = Math.min(6, Math.max(1, Math.ceil(field.text.length / 16)));
  input.dataset.field = field.name;
  if (field.open) input.dataset.open = "";
  input.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { input.value = field.text; input.select(); }
    if (e.key !== "Enter") return;
    e.preventDefault();
    if (e.repeat) return;    // a held key must not confirm a row of fields
    if (input.value !== field.text) act(target, input.value.trim() ? "set" : "absent", input.value);
    else if (field.open) {
      if (field.status === "abstain") toast("Type the value, or choose Not on the bill.");
      else act(target, "confirm");
    } else advance();
  });
  const absent = () => act(target, "absent");
  const button = field.decision
    ? el("button", { textContent: "Undo", className: "quiet", onclick: () => decide(target, "undo").then(focusNext) })
    : settled && field.text
      ? el("button", { className: "quiet", title: "Not on the bill", "aria-label": `${field.label}: not on the bill`, onclick: absent }, icon("out"))
      : field.open || field.text
        ? el("button", { textContent: "Not on the bill", className: "quiet", onclick: absent }) : el("span");
  const row = el("div", { className: `field ${field.open ? "open" : ""}` },
    el("label", { htmlFor: input.id, textContent: field.label }), input, button);
  const why = field.reasons.join(" ");
  const say = (tone, shape, text) => {
    row.append(el("p", { className: `why ${tone}`, id: `why-${field.name}` }, icon(shape), sentence(text)));
    input.setAttribute("aria-describedby", `why-${field.name}`);
  };
  if (field.decision) say("done", "check", DECIDED[field.decision]);
  else if (field.flagged && !field.open) say("done", "check", "Using it as printed");
  else if (why && !state.bill.failed) {
    if (why === shared) input.setAttribute("aria-describedby", "shared-reason");
    else say("", "doubt", why);
  }
  return row;
}

// A reason that most of the open fields share is said once, above them.
function sharedReason(fields) {
  const seen = {};
  for (const f of fields) if (f.open && f.reasons.length) seen[f.reasons.join(" ")] = (seen[f.reasons.join(" ")] || 0) + 1;
  const [text, times] = Object.entries(seen).sort((a, b) => b[1] - a[1])[0] || ["", 0];
  return times >= 3 && !state.bill.failed ? text : "";
}

const LINE_HEADS = { description: "Description", hsn: "HSN", quantity: "Qty", unit: "Unit", rate: "Rate",
  taxable_amount: "Amount", gst_rate: "GST%" };
const FIGURES = new Set(["quantity", "rate", "taxable_amount", "gst_rate"]);

function linesBlock() {
  const { bill } = state;
  let edited = false;
  const rows = new Map();    // table row -> its inputs
  const body = el("tbody");
  const addRow = (line = {}) => {
    const inputs = Object.keys(LINE_HEADS).map((key) => [key, el("input", { value: line[key] || "", placeholder: LINE_HEADS[key],
      "aria-label": LINE_HEADS[key], className: FIGURES.has(key) ? "num" : "" })]);
    const remove = el("button", { title: "Remove this row", "aria-label": "Remove this row", className: "quiet",
      onclick: () => { rows.delete(row); row.remove(); edited = true; } }, icon("cross"));
    const row = el("tr", {}, ...inputs.map(([key, input]) => el("td", { className: key === "description" ? "wide" : "" }, input)), el("td", {}, remove));
    rows.set(row, Object.fromEntries(inputs));
    body.append(row);
    return inputs[0][1];
  };
  bill.lines.forEach(addRow);
  const save = () => act("lines", edited ? "set" : "confirm", edited
    ? [...rows.values()].map((row) => Object.fromEntries(Object.entries(row).map(([k, input]) => [k, input.value]))) : undefined);
  const table = el("table", { className: "lines" },
    el("thead", {}, el("tr", {}, ...Object.entries(LINE_HEADS).map(([key, h]) =>
      el("th", { textContent: h, className: key === "description" ? "wide" : FIGURES.has(key) ? "num" : "" })), el("th"))),
    body);
  table.addEventListener("input", () => (edited = true));
  table.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && e.target.tagName === "INPUT" && !e.repeat) { e.preventDefault(); save(); }
  });
  const confirm = el("button", { textContent: "Confirm line items", onclick: save });
  if (bill.lines_open) confirm.dataset.open = "";
  const add = el("button", { onclick: () => { edited = true; addRow().focus(); } }, icon("plus"), "Add row");
  const block = el("div", { className: "block" }, table, el("div", { className: "foot" }, add, confirm));
  if (bill.lines_flagged) {
    const why = bill.lines_reasons.join(" ");
    block.prepend(bill.lines_open ? note("doubt", `Check the line items. ${why}`) : note("check", `Line items checked. ${why}`, "fine"));
  }
  return block;
}

const STATUS = { accepted: ["ok", "check"], reviewed: ["ok", "check"], "not reviewed": ["check", "doubt"], "left out": ["", "out"] };

function fold(title, ...content) {
  return el("details", {}, el("summary", {}, icon("turn"), el("span", { textContent: title })), ...content);
}

function renderPanel() {
  const { bill } = state;
  const panel = $("#panel");
  panel.scrollTop = 0;
  const text = (name) => bill.fields?.find((f) => f.name === name)?.text || "";
  const total = rupees(text("invoice_total"));
  const [tone, shape] = !bill.read ? ["", "wait"] : bill.failed && bill.outstanding ? ["bad", "alert"] : STATUS[bill.status];
  const words = !bill.read ? "Waiting" : bill.outstanding ? `${bill.outstanding} to check` : bill.status[0].toUpperCase() + bill.status.slice(1);
  const head = el("div", { className: "bar" },
    el("div", { className: "what" }, el("h1", { textContent: text("supplier_name") || bill.filename }),
      el("p", { className: "sub", textContent: total ? `Total ${total}` : bill.read ? "No total read" : "Not read yet" })),
    el("span", { className: "grow" }), el("span", { className: `badge ${tone}` }, icon(shape), words));
  const parts = [];
  const fill = () => panel.replaceChildren(head, el("div", { className: "sheet" }, ...parts));
  if (!bill.read) {
    parts.push(el("p", { className: "lead", textContent: "It will appear here when it has been read." }));
    return fill();
  }
  if (bill.left_out) {
    parts.push(el("p", { textContent: "This bill is left out of the register." }),
      el("div", { className: "foot" }, el("button", { textContent: "Put it back", onclick: () => decide("out", "undo").then(focusNext) })));
    return fill();
  }
  if (bill.duplicate_of.length) parts.push(note("doubt",
    `Possible duplicate: same supplier GSTIN and invoice number as ${bill.duplicate_of.join(", ")}.`));
  if (bill.errors.length) parts.push(note("alert", bill.errors.join(" "), "bad"));
  if (bill.failed) parts.push(el("p", { textContent: "Read it again, type the values from the paper bill, or leave it out." }),
    el("div", { className: "foot" }, el("button", { textContent: "Read again", onclick: () => reread(bill.id) })));
  parts.push(...bill.notes.map((line) => note("doubt", line)));
  parts.push(...bill.problems.map(problemCard));

  const flagged = bill.fields.filter((f) => f.flagged || f.decision);
  if (flagged.length) {
    const shared = sharedReason(flagged);
    parts.push(el("h2", { textContent: "Fields to check" }));
    if (shared) parts.push(el("p", { className: "shared", id: "shared-reason",
      textContent: shared.startsWith("See ") ? shared : `Unless noted below: ${shared[0].toLowerCase()}${shared.slice(1)}` }));
    parts.push(el("div", { className: "fields" }, ...flagged.map((f) => fieldRow(f, shared))));
  }
  if (bill.lines_flagged) parts.push(el("h2", { textContent: "Line items" }), linesBlock());

  if (bill.bill_open) {
    const ok = el("button", { textContent: "I have checked this bill", className: "primary",
      onclick: () => act("bill", "confirm") });
    ok.dataset.open = "";
    parts.push(note("doubt", "No single field is flagged, but this bill was not accepted. Compare it with the page.", "", ok));
  }
  if (!parts.length) parts.push(note("check", "Every field on this bill was accepted. Nothing needs checking.", "fine"));
  const rest = bill.fields.filter((f) => !flagged.includes(f));
  if (rest.length) parts.push(fold(`Accepted fields (${rest.length})`, el("div", { className: "settled-fields" }, ...rest.map((f) => fieldRow(f, "", true)))));
  if (!bill.lines_flagged) parts.push(fold(`Line items (${bill.lines.length})`, linesBlock()));
  const key = (name) => el("kbd", { textContent: name });
  parts.push(el("div", { className: "foot" }, el("button", { textContent: "Leave bill out", onclick: () => act("out", "confirm") })),
    el("p", { className: "hint" }, el("span", {}, key("Enter"), " confirms and moves on"), el("span", {}, key("Esc"), " restores a value"),
      el("span", {}, key("Alt"), " ", key("\u2191"), " ", key("\u2193"), " changes bill")));
  fill();
}

document.addEventListener("keydown", (e) => {
  if (!e.altKey || !["ArrowUp", "ArrowDown"].includes(e.key) || $("#review").hidden) return;
  e.preventDefault();
  const { bills } = state.batch;
  const at = bills.findIndex((b) => b.id === state.billId) + (e.key === "ArrowDown" ? 1 : -1);
  if (bills[at]) openBill(bills[at].id).then(focusNext);
});

// --- export ------------------------------------------------------------------

async function showExport() {
  const data = await api(`${base()}/export`);
  const s = data.summary;
  const names = (label, list) => list.length ? el("p", { className: "names", textContent: `${label} (${list.length}): ${list.join(", ")}` }) : null;
  const unfinished = s.not_reviewed.length + s.not_read.length;
  $("#export-lead").textContent = `${count(data.rows.length, "bill")} in ${state.batch.name}`;
  const tally = (number, words, tone = "") => el("div", { className: number ? tone : "" }, el("b", { textContent: number }), el("span", { textContent: words }));
  $("#export-summary").replaceChildren(...[
    el("div", { className: "tally" }, tally(s.accepted, "accepted without changes", "ok"), tally(s.reviewed, "reviewed by a person", "ok"),
      tally(unfinished, "not finished", "check"), tally(data.line_count, "line items")),
    unfinished ? note("doubt", "This register is a draft. Unfinished bills are marked in the Status column; do not file from them.", "",
      el("span"), el("div", {}, names("Not reviewed", s.not_reviewed), names("Not read yet", s.not_read))) : null,
    s.duplicates.length ? note("doubt", `Possible duplicates (${s.duplicates.length}): ${s.duplicates.join(", ")}`) : null,
    names("Left out", s.left_out),
  ].filter(Boolean));
  const amounts = new Set(["Taxable value", "CGST", "SGST", "IGST", "Round-off", "Total"]);
  const codes = new Set(["Supplier GSTIN", "Invoice number"]);
  const indian = (text) => text && Number(text).toLocaleString("en-IN", { minimumFractionDigits: 2 });
  // The first cell of a row opens its bill. Two files of one name cannot be told apart here: no link then.
  const billOf = (row) => {
    const same = state.batch.bills.filter((b) => b.filename === row[data.header.indexOf("File")]);
    return same.length === 1 && same[0].state === "read" ? same[0].id : null;
  };
  const opener = (text, id) => el("td", { title: text }, el("button", { type: "button", className: "opens", textContent: text || "Open bill",
    onclick: async () => { await openBill(id); location.hash = state.batch.id; } }));
  const cellOf = (text, head, row) => {
    if (head === "Supplier name" && billOf(row)) return opener(text, billOf(row));
    if (amounts.has(head)) return el("td", { className: "num", textContent: indian(text) });
    if (head === "Status" && text) {
      const [tone, shape] = STATUS[text] || ["", "wait"];
      return el("td", {}, el("span", { className: `state ${tone}` }, icon(shape), text[0].toUpperCase() + text.slice(1)));
    }
    return el("td", { textContent: text, title: text, className: codes.has(head) ? "code" : head === "Note" && text ? "wrap" : "" });
  };
  $("#register").replaceChildren(
    el("thead", {}, el("tr", {}, ...data.header.map((h) => el("th", { textContent: h, className: amounts.has(h) ? "num" : "" })))),
    el("tbody", {}, ...data.rows.map((row) => el("tr", {}, ...row.map((text, i) => cellOf(text, data.header[i], row))))));
  $("#get-register").href = `${base()}/export/register`;
  $("#get-lines").href = `${base()}/export/lines`;
}

// --- start up ----------------------------------------------------------------

$("#reviewer").value = localStorage.getItem("reviewer") || "";
$("#reviewer").addEventListener("change", (e) => localStorage.setItem("reviewer", e.target.value));
$("#tab-review").addEventListener("click", () => (location.hash = state.batch.id));
$("#tab-export").addEventListener("click", () => (location.hash = `${state.batch.id}/export`));
$("#retry").addEventListener("click", () => api("/api/resume", { method: "POST" }).then(refresh));
window.addEventListener("hashchange", route);
setInterval(() => {
  if (state.batch?.bills?.some((b) => b.state !== "read")) refresh();
}, 1000);
api("/api/batches").then((d) => ($("#demo").hidden = !d.demo));
route();
