// Notes as a PDF (ADR 0074): the page prints a clean copy in a hidden frame and the browser's print dialog saves it as a PDF, so
// nothing is installed and nothing leaves the device. The page's title is the file name the browser proposes.
import { $ } from "./state.js";
import { lang, t } from "./i18n.js";
import { clean } from "./notes_html.js";

const STYLE = `@page { margin: 18mm; } body { font: 12pt/1.55 Helvetica, Arial, sans-serif; color: #000; }
  h1 { font-size: 20pt; margin: 0 0 2pt; } .meta { color: #555; margin: 0 0 18pt; } h2 { font-size: 16pt; } h3 { font-size: 13pt; }
  p, div { margin: 0 0 6pt; } ul, ol { margin: 0 0 6pt; padding-left: 20pt; }`;

function stamp() {
  const now = new Date(), two = (n) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
}

const esc = (text) => text.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

function document_(title) {  // a page of its own: only escaped words and the cleaned notes go into it
  const meta = `${esc($("room").value)} · ${stamp()}`;
  return `<!doctype html><html lang="${esc(lang())}"><head><meta charset="utf-8"><title>${esc(title)}</title><style>${STYLE}</style></head>`
    + `<body><h1>${esc(t("notes.heading"))}</h1><p class="meta">${meta}</p>${clean($("notes-editor").innerHTML)}</body></html>`;
}

export function downloadNotes() {
  const title = `${t("notes.file")}-${$("room").value || "meeting"}-${stamp()}`, was = document.title;
  const frame = Object.assign(document.createElement("iframe"), { id: "notes-print", title, srcdoc: document_(title) });
  frame.style.cssText = "position:fixed;right:0;bottom:0;width:0;height:0;border:0";
  frame.onload = () => {
    document.title = title;  // Chrome proposes it as the file name
    frame.contentWindow.focus();
    frame.contentWindow.print();
    setTimeout(() => { document.title = was; frame.remove(); }, 1500);
  };
  document.body.append(frame);
}
