// The page: the rows on the left, the selected row's label on the right.
// The rows are kept here, as they are in the sheet; what is missing in them and
// what their labels look like comes from Python (web/app.py).

import { api, Problem } from "./bridge.js";
import { count, h, icon, put } from "./dom.js";

const app = document.getElementById("app");
const live = document.getElementById("live");
const hello = await api.hello();
const { columns, layouts } = hello;
const WIDTH = 10; // the sheet's columns, A to J

const state = {
  settings: hello.settings,
  rows: [],
  selected: 0,
  checked: { labels: 0, pages: 0, rows: {} },
  news: null, // { text, undo, also }: what just happened, and the way back
  pdf: null,
  pictures: null,
};

// ---- small things ----

const computerIsDark = matchMedia("(prefers-color-scheme: dark)");
function showTheme() {
  const { appearance } = state.settings;
  const dark = appearance === "system" ? computerIsDark.matches : appearance === "dark";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
}
computerIsDark.addEventListener("change", showTheme);

function say(text) {
  live.textContent = "";
  requestAnimationFrame(() => { live.textContent = text; });
}

async function attempt(work) {
  try {
    return await work();
  } catch (error) {
    const known = error instanceof Problem;
    showDialog(known ? error.title : "Det gik galt", h("p", {}, error.message), [h("button.button.primary", { autofocus: true }, "OK")]);
    return undefined;
  }
}

function showDialog(title, content, buttons) {
  if (document.querySelector("dialog")) return;
  const dialog = h("dialog", { "aria-label": title, onclose: () => dialog.remove() },
    h("h2", {}, title), content,
    h("form.dialog-buttons", { method: "dialog" }, buttons));
  document.body.append(dialog);
  dialog.showModal();
}

const filled = (row) => row.some((cell) => cell.trim());
const emptyRow = () => Array(WIDTH).fill("");

// ---- the rows ----

const shownColumns = () => [
  { key: "varenr", title: "Varenr.", missing: "Mangler" },
  { key: "navn", title: "Varenavn", missing: "Mangler", long: true },
  ...(state.settings.per_stk ? [{ key: "stk", title: "STK", missing: "Mangler", empty: "1" }] : []),
  { key: "vejl", title: "Vejl. pris", empty: "Ingen", long: true },
  { key: "pris", title: "Vores pris", missing: "Mangler" },
];

// Change the rows, with a way back
function change(rows, text, { also = null, select = 0 } = {}) {
  const before = { rows: state.rows, selected: state.selected };
  state.rows = rows;
  state.selected = Math.max(0, Math.min(select, rows.length - 1));
  state.pdf = null;
  state.news = text ? { text, also, undo: () => {
    Object.assign(state, before, { news: null, pdf: null });
    draw();
    check();
  } } : null;
  draw();
  check().then(() => { // which may make the rows taller
    document.querySelector(".sheet tr.selected")?.scrollIntoView({ block: "nearest" });
  });
  if (text) say(text);
}

function take({ rows, headings }) {
  const before = state.rows.filter(filled);
  const left = headings.length ? ` ${headings.map((text) => `»${text}«`).join(", ")} er en overskrift og er ikke med.` : "";
  const added = `${count(rows.length, "række", "rækker")} sat ind.`;
  if (!before.length) {
    change(rows, left ? added + left : null);
    say(added + left);
    return;
  }
  change(rows, `${added} De gamle er væk.${left}`, {
    also: { text: "Behold begge", do: () => change([...before, ...rows], `${added} De gamle er også med.`, { select: before.length }) },
  });
}

const pasteRows = () => attempt(async () => take(await api.paste()));

// Text with tabs or several lines is rows, or a column of prices; a single cell
// is left for the field it is pasted in
document.addEventListener("paste", (event) => {
  if (document.querySelector("dialog")) return;
  const text = event.clipboardData.getData("text/plain");
  const field = event.target.closest?.(".sheet .field");
  if (field && !/[\t\n]/.test(text.trim())) return;
  event.preventDefault();
  if (field && !text.includes("\t")) fillDown(field, text);
  else attempt(async () => take(await api.read(text)));
});

function fillDown(field, text) {
  const first = Number(field.dataset.row), column = columns[field.dataset.column];
  const values = text.replace(/\r?\n$/, "").split(/\r?\n/);
  const rows = state.rows.map((row, index) => {
    const value = values[index - first];
    return value === undefined ? row : row.with(column, value.trim());
  });
  const used = Math.min(values.length, rows.length - first);
  const left = values.length - used;
  change(rows, `${count(used, "celle", "celler")} udfyldt.${left ? ` ${left} var der ikke rækker til.` : ""}`, { select: first });
}

let checking = 0;
async function check() {
  const mine = ++checking;
  const checked = await attempt(() => api.check(state.rows));
  if (!checked || mine !== checking) return;
  state.checked = checked;
  mark();
  drawFoot();
  drawSummary();
  drawPreview();
}

let typing;
function typed(event) {
  const { row, column } = event.target.dataset;
  const value = event.target.value.replace(/\s*\n\s*/g, " ");
  if (value !== event.target.value) event.target.value = value;
  state.rows[row] = state.rows[row].with(columns[column], value);
  event.target.parentElement.dataset.value = value;
  if (state.pdf || state.news) { state.pdf = null; state.news = null; drawNews(); }
  clearTimeout(typing);
  typing = setTimeout(check, 120);
}

function select(index) {
  if (index === state.selected) return;
  state.selected = index;
  mark();
  drawPreview();
}

const fieldAt = (row, column) => document.querySelector(`.sheet .field[data-row="${row}"][data-column="${column}"]`);

// A long text gets the lines it needs: the copy in data-value gives the height
function cell({ key, title, long }, row, index) {
  const value = row[columns[key]];
  return h("td", { class: key },
    h(long ? "div.cell.long" : "div.cell", { "data-value": value },
      h(`${long ? "textarea" : "input"}.field`, { value, rows: long && 1, "data-row": index, "data-column": key, key: `${index}-${key}`, "aria-label": `${title}, række ${index + 1}`, spellcheck: "false", autocomplete: "off", oninput: typed, onkeydown: moveBetweenRows })),
    h("span.read", {}));
}

function moveBetweenRows(event) {
  const step = { ArrowDown: 1, Enter: 1, ArrowUp: -1 }[event.key];
  if (!step || event.isComposing) return;
  event.preventDefault();
  const { row, column } = event.target.dataset;
  const next = fieldAt(Number(row) + step, column);
  next?.focus();
  next?.select();
}

function remove(index) {
  const name = state.rows[index][columns.navn] || `Række ${index + 1}`;
  change(state.rows.filter((_, other) => other !== index), `»${name}« er fjernet.`, { select: index });
  fieldAt(state.selected, "varenr")?.focus();
}

function addRow() {
  change([...state.rows, emptyRow()], null, { select: state.rows.length });
  fieldAt(state.selected, "varenr").focus();
}

const incomplete = () => state.rows.map((_, index) => index).filter((index) => state.checked.rows[index]?.missing.length);

function nextIncomplete() {
  const all = incomplete();
  const index = all.find((one) => one > state.selected) ?? all[0];
  const column = shownColumns().find(({ key }) => state.checked.rows[index].missing.includes(columns[key]));
  const field = fieldAt(index, column.key);
  field.scrollIntoView({ block: "center" });
  field.focus();
}

function sheet() {
  const shown = shownColumns();
  return h("div.sheet.paper", { "data-scroll": "sheet", onfocusin: (event) => event.target.dataset.row && select(Number(event.target.dataset.row)) },
    h("table", {},
      h("thead", {}, h("tr", {}, h("th.nr", {}, h("span.sr-only", {}, "Række")), shown.map(({ key, title }) => h(`th.${key}`, { scope: "col" }, title)), h("th.end", {}, h("span.sr-only", {}, "Fjern")))),
      h("tbody", {}, state.rows.map((row, index) => h("tr", { "data-index": index, onmousedown: () => select(index) },
        h("th.nr", { scope: "row" }, index + 1),
        shown.map((column) => cell(column, row, index)),
        h("td.end", {}, h("button.remove", { title: "Fjern rækken", "aria-label": `Fjern række ${index + 1}`, onclick: () => remove(index) }, icon("close", 16))))))),
    h("button.add", { onclick: addRow }, icon("plus", 16), "Tilføj række"));
}

// What is missing, and the price as it was read where that isn't plain
const digits = (text) => text.replace(/\D/g, "");
function mark() {
  for (const tr of document.querySelectorAll(".sheet tbody tr")) {
    const index = Number(tr.dataset.index);
    const answer = state.checked.rows[index];
    tr.classList.toggle("selected", index === state.selected);
    tr.classList.toggle("incomplete", Boolean(answer?.missing.length));
    for (const { key, missing, empty } of shownColumns()) {
      const field = tr.querySelector(`[data-column="${key}"]`);
      const isMissing = Boolean(answer?.missing.includes(columns[key]));
      field.closest("td").classList.toggle("missing", isMissing);
      field.setAttribute("aria-invalid", isMissing);
      field.placeholder = !answer ? "" : isMissing ? missing : empty ?? "";
      const read = answer && (key === "vejl" || key === "pris") ? answer[key] : "";
      tr.querySelector(`td.${key} .read`).textContent = read && digits(read) !== digits(field.value) ? `→ ${read}` : "";
    }
  }
}

// ---- the label ----

let drawing = 0;
async function drawPreview() {
  const mine = ++drawing;
  const row = state.rows[state.selected];
  if (!row) return;
  const pictures = await attempt(() => api.preview(row));
  if (!pictures || mine !== drawing) return;
  state.pictures = pictures;
  const name = row[columns.navn] || "uden navn";
  const place = document.querySelector(".preview");
  if (!place) return;
  put(place, pictures.label
    ? h("img", { src: pictures.label, alt: `Labelen til ${name}` })
    : h("p.hint", {}, "Rækken er tom."));
  document.querySelector(".preview-title").textContent = `Label til række ${state.selected + 1}${state.checked.rows[state.selected]?.missing.length ? " – udskrives ikke" : ""}`;
  for (const { key } of layouts) {
    const image = document.querySelector(`.layout[data-layout="${key}"] img`);
    if (pictures.layouts[key]) image.src = pictures.layouts[key];
  }
}

const changeSetting = (key, value) => attempt(async () => {
  state.settings = await api.change_setting(key, value);
});

async function chooseLayout(key) {
  await changeSetting("default_layout", key);
  forgetPdf();
  drawPreview();
}

function forgetPdf() {
  if (!state.pdf) return;
  state.pdf = null;
  drawNews();
}

const layoutChoice = () => h("fieldset.layouts", {}, h("legend", {}, "Layout"),
  layouts.map(({ key, name }) => h("label.layout", { "data-layout": key },
    h("input", { type: "radio", name: "layout", checked: state.settings.default_layout === key, onchange: () => chooseLayout(key) }),
    h("img", { alt: "", src: state.pictures?.layouts[key] }),
    h("span", {}, name))));

const option = (key, title, done) => h("label.setting", {},
  h("span", {}, title),
  h("input.switch", { type: "checkbox", role: "switch", key, checked: state.settings[key], onchange: async (event) => { await changeSetting(key, event.target.checked); forgetPdf(); done(); } }));

// ---- the PDF ----

const makePdf = () => attempt(async () => {
  if (!state.checked.labels) return;
  const { pdf } = await api.make_pdf(state.rows);
  if (!pdf) return;
  Object.assign(state, { pdf, news: null });
  drawNews();
  say(`PDF'en er gemt: ${pdf.name}`);
});

// ---- the parts that change by themselves ----

function drawNews() {
  const place = document.querySelector(".region-news");
  if (!place) return;
  const { news, pdf } = state;
  put(place, pdf ? h("div.note.ok-note", {}, icon("checkCircle"),
    h("span", {}, h("b", {}, `PDF'en er gemt: ${pdf.name}`), h("small", {}, `I ${pdf.folder}`)),
    h("button.button.small.quiet", { onclick: () => attempt(() => api.show_pdf()) }, icon("folder", 18), "Vis i mappe"),
    h("button.button.small", { onclick: () => attempt(() => api.open_pdf()) }, "Åbn PDF"))
    : news ? h("div.note", {}, h("span", {}, news.text),
      news.also && h("button.button.small.quiet", { onclick: news.also.do }, news.also.text),
      h("button.button.small", { onclick: news.undo }, icon("undo", 18), "Fortryd")) : null);
}

function drawSummary() {
  const place = document.querySelector(".region-summary");
  if (!place) return;
  const left = incomplete().length;
  put(place, h("p.sub", {}, count(state.rows.filter(filled).length, "række", "rækker")),
    left ? h("button.incomplete-link", { key: "incomplete", onclick: nextIncomplete }, icon("warn", 18), `${count(left, "række", "rækker")} udskrives ikke`) : null);
}

function drawFoot() {
  const place = document.querySelector(".region-foot");
  if (!place) return;
  const { labels, pages } = state.checked;
  put(place,
    h("p", {}, labels ? [h("b", {}, count(labels, "label", "labels")), ` på ${count(pages, "side", "sider")}`] : "Ingen rækker er klar til udskrift."),
    h("button.button.primary.big", { key: "pdf", disabled: !labels, onclick: makePdf }, "Lav PDF"));
}

// ---- the window ----

const gear = () => h("button.button.only-icon", { key: "gear", title: "Indstillinger", "aria-label": "Indstillinger", onclick: openSettings }, icon("gear", 22));

function openSettings() {
  const choices = [["system", "Auto"], ["light", "Lyst"], ["dark", "Mørkt"]];
  showDialog("Indstillinger", h("div", {},
    h("div.setting", {}, h("span", {}, h("b", {}, "Lyst eller mørkt"), h("small", {}, "Auto følger computeren.")),
      h("fieldset.segments", { "aria-label": "Lyst eller mørkt" }, choices.map(([value, name]) => h("label", {},
        h("input", { type: "radio", name: "appearance", checked: state.settings.appearance === value, onchange: async () => { await changeSetting("appearance", value); showTheme(); } }), name)))),
    h("div.about", {}, h("button.button.small", { type: "button", onclick: openManual }, "Vejledning"), `Label Printer ${hello.version}`)),
  [h("button.button.primary", {}, "Luk")]);
}

const openManual = () => attempt(() => api.open_manual());

const shortcut = (key) => `${hello.mac ? "⌘" : "Ctrl+"}${key}`;

const startPage = () => h("div.window", {},
  h("header.head", {}, h("span.spacer"), gear()),
  h("main.start-page", {}, h("section.drop.paper", {},
    h("p.eyebrow", {}, "Label Printer"),
    h("h1", {}, "Sæt rækkerne ind"),
    h("p", {}, "Markér rækkerne i Google Sheets fra kolonne A til og med »Pris pr stk«, og kopiér dem."),
    h("hr"),
    h("div.row", {}, h("button.button.primary.big", { key: "paste", autofocus: true, onclick: pasteRows }, icon("paste"), "Sæt ind", h("kbd", {}, shortcut("V"))),
      h("button.button.quiet", { onclick: addRow }, "Skriv selv"))),
  h("div.region-news")));

const workPage = () => h("div.window", {},
  h("header.head", {}, h("h1", {}, "Labels"), h("div.region-summary"), h("span.spacer"),
    h("button.button.quiet", { key: "clear", onclick: () => change([], "Alle rækker er fjernet.") }, "Fjern alle"),
    h("button.button", { key: "paste-new", title: shortcut("V"), onclick: pasteRows }, icon("paste"), "Sæt nye ind"),
    gear()),
  h("div.region-news"),
  h("main.work", {}, sheet(),
    h("aside.side", {},
      h("div.side-scroll", { "data-scroll": "side" },
        h("h2.preview-title", {}, "Label"),
        h("div.preview.paper"),
        layoutChoice(),
        option("per_stk", "Én label pr. stk", () => { draw(); check(); }),
        option("cut_line", "Skærelinje midt på siden", () => {})),
      h("div.region-foot"))));

function draw() {
  put(app, state.rows.length ? workPage() : startPage());
  drawNews();
  if (!state.rows.length) { document.querySelector('[data-key="paste"]').focus(); return; }
  mark();
  drawSummary();
  drawFoot();
  if (state.pictures?.label) put(document.querySelector(".preview"), h("img", { src: state.pictures.label, alt: "" }));
}

document.addEventListener("keydown", (event) => {
  if (!(hello.mac ? event.metaKey : event.ctrlKey) || event.altKey || document.querySelector("dialog")) return;
  const key = event.key.toLowerCase();
  if (key === "v" && hello.mac && !event.target.closest(".field")) { // a Mac only pastes in fields by itself
    event.preventDefault();
    pasteRows();
  } else if (key === ",") {
    event.preventDefault();
    openSettings();
  } else if (key === "p" || key === "s") {
    event.preventDefault();
    makePdf();
  } else if (key === "z" && state.news && !event.target.closest("input, textarea")) {
    event.preventDefault();
    state.news.undo();
  }
});

const commands = { paste: pasteRows, pdf: makePdf, settings: openSettings, manual: openManual };
window.labelPrinter = {
  command: (name) => { if (!document.querySelector("dialog")) commands[name](); }, // from the Mac's menu bar
  read: (text) => attempt(async () => take(await api.read(text))),
};
window.addEventListener("error", (event) => api.report(`${event.message} (${event.filename}:${event.lineno})`));
window.addEventListener("unhandledrejection", (event) => api.report(event.reason?.stack ?? event.reason));

showTheme();
draw();
