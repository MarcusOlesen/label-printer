// Making elements. Text is always set as text, never as HTML: the rows come
// from a spreadsheet.

export function h(tag, props = {}, ...children) {
  const [name, ...classes] = tag.split(".");
  const element = document.createElement(name || "div");
  if (classes.length) element.className = classes.join(" ");
  for (const [key, value] of Object.entries(props ?? {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) element.addEventListener(key.slice(2).toLowerCase(), value);
    else if (key === "class") element.classList.add(...value.split(" ").filter(Boolean));
    else if (key === "value" || key === "checked") element[key] = value;
    else if (key === "style") Object.assign(element.style, value);
    else if (key === "key") element.dataset.key = value;
    else element.setAttribute(key, value === true ? "" : value);
  }
  element.append(...children.flat(3).filter((child) => child !== null && child !== undefined && child !== false));
  return element;
}

// Replace what is in a place, keeping the keyboard focus, the caret and how far
// things are scrolled. Elements are recognised by their key.
export function put(place, ...content) {
  const focused = place.contains(document.activeElement) ? document.activeElement : null;
  const key = focused?.closest("[data-key]")?.dataset.key;
  const caret = focused && "selectionStart" in focused ? safely(() => [focused.selectionStart, focused.selectionEnd]) : null;
  const scrolled = [...place.querySelectorAll("[data-scroll]")].map((e) => [e.dataset.scroll, e.scrollTop, e.scrollLeft]);
  place.replaceChildren(...content.flat(3).filter(Boolean));
  for (const [name, top, left] of scrolled) {
    const element = place.querySelector(`[data-scroll="${name}"]`);
    if (element) [element.scrollTop, element.scrollLeft] = [top, left];
  }
  if (key) {
    const element = place.querySelector(`[data-key="${CSS.escape(key)}"]`);
    element?.focus({ preventScroll: true });
    if (caret && element && "selectionStart" in element) safely(() => element.setSelectionRange(...caret));
  }
}

function safely(work) {
  try { return work(); } catch { return null; }
}

const PATHS = {
  gear: '<path d="M8.4 4.3L8.6 1.9L11.4 1.9L11.6 4.3L12.9 4.9L14.8 3.3L16.7 5.2L15.1 7.1L15.7 8.4L18.1 8.6L18.1 11.4L15.7 11.6L15.1 12.9L16.7 14.8L14.8 16.7L12.9 15.1L11.6 15.7L11.4 18.1L8.6 18.1L8.4 15.7L7.1 15.1L5.2 16.7L3.3 14.8L4.9 12.9L4.3 11.6L1.9 11.4L1.9 8.6L4.3 8.4L4.9 7.1L3.3 5.2L5.2 3.3L7.1 4.9z"/><circle cx="10" cy="10" r="2.5"/>',
  checkCircle: '<circle cx="10" cy="10" r="7.6"/><path d="M6.5 10.3l2.5 2.5 4.6-5.2"/>',
  warn: '<path d="M10 3L2.4 16.4h15.2z"/><path d="M10 8v4M10 14.2v.2"/>',
  folder: '<path d="M2.6 15.6V4.6h5l1.8 2h8v9z"/>',
  undo: '<path d="M4 8.5h8a4.2 4.2 0 0 1 0 8.4H8"/><path d="M7.4 5L3.8 8.5 7.4 12"/>',
  paste: '<path d="M7 4H4.4v13h11.2V4H13"/><rect x="7" y="2.4" width="6" height="3.4" rx="1"/>',
  plus: '<path d="M10 4v12M4 10h12"/>',
  close: '<path d="M5 5l10 10M15 5L5 15"/>',
};

export function icon(name, size = 20) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  for (const [key, value] of Object.entries({
    class: "ic", viewBox: "0 0 20 20", width: size, height: size, fill: "none", stroke: "currentColor",
    "stroke-width": 1.7, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true",
  })) svg.setAttribute(key, value);
  svg.innerHTML = PATHS[name]; // the only HTML that is set, and it is all above
  return svg;
}

export const count = (number, one, more) => `${number} ${number === 1 ? one : more}`;
