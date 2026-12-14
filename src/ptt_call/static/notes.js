// The meeting notes (ADR 0074): one rich-text document for everybody. It is saved as you type, shared with everybody at once,
// and kept in the meeting's file. Last save wins; somebody else's change waits until you pause, so it never lands under your fingers.
import { $, me, send } from "./state.js";
import { t } from "./i18n.js";
import { clean } from "./notes_html.js";
import { downloadNotes } from "./notes_print.js";

const editor = $("notes-editor"), status = $("notes-status");
const SAVE_MS = 700, IDLE_MS = 1500, RETRY_MS = 2000;  // after the last key: save; before applying somebody else's change: pause; no connection: try again
let dirty = false, lastInput = 0, timer = 0, waiting = null, by = "";

function paint() {
  const words = t(dirty ? "notes.saving" : "notes.saved");
  status.textContent = by && by !== me() && !dirty ? `${words} · ${t("notes.by", { name: by })}` : words;
}

function caret() {  // where the cursor is, as a count of characters, to put it back after a change from somebody else
  const selection = getSelection();
  if (!selection.rangeCount || !editor.contains(selection.anchorNode)) return null;
  const range = selection.getRangeAt(0).cloneRange();
  range.selectNodeContents(editor);
  range.setEnd(selection.anchorNode, selection.anchorOffset);
  return range.toString().length;
}

function place(offset) {
  const walker = document.createTreeWalker(editor, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(), left = offset; node; node = walker.nextNode()) {
    if (left <= node.length) { const range = document.createRange(); range.setStart(node, left); range.collapse(true); getSelection().removeAllRanges(); getSelection().addRange(range); return; }
    left -= node.length;
  }
}

function apply(doc) {
  const keep = document.activeElement === editor ? caret() : null;
  editor.innerHTML = clean(doc.html);  // the server already cleaned it: this is the second wall
  if (keep !== null) place(keep);
  by = doc.by;
  paint();
}

function maybeApply() {
  if (!waiting) return;
  if (dirty || (document.activeElement === editor && Date.now() - lastInput < IDLE_MS)) return void setTimeout(maybeApply, 500);
  apply(waiting);
  waiting = null;
}

export function gotNotes(m) { waiting = m; maybeApply(); }  // somebody else's version, or the one the meeting already had

export function gotSaved() { by = me(); paint(); maybeApply(); }

function save() {
  if (!dirty) return;
  if (send("notes_set", { html: editor.innerHTML })) dirty = false;
  else timer = setTimeout(save, RETRY_MS);  // no connection yet: the text stays here and goes later
  paint();
}

editor.addEventListener("input", () => {
  dirty = true;
  lastInput = Date.now();
  paint();
  clearTimeout(timer);
  timer = setTimeout(save, SAVE_MS);
});

editor.addEventListener("paste", (event) => {  // what is pasted is its words only
  event.preventDefault();
  document.execCommand("insertText", false, event.clipboardData.getData("text/plain"));
});

function run(command) {
  editor.focus();
  if (command === "heading") document.execCommand("formatBlock", false, document.queryCommandValue("formatBlock").toLowerCase() === "h3" ? "p" : "h3");
  else if (command === "clear") { document.execCommand("removeFormat"); document.execCommand("formatBlock", false, "p"); }
  else document.execCommand({ bold: "bold", italic: "italic", underline: "underline", ul: "insertUnorderedList", ol: "insertOrderedList" }[command]);
  editor.dispatchEvent(new Event("input"));
}

document.querySelectorAll("#notes-bar [data-cmd]").forEach((button) => {
  button.onmousedown = (event) => event.preventDefault();  // the selection stays in the text
  button.onclick = () => run(button.dataset.cmd);
});
$("notes-pdf").onclick = downloadNotes;
paint();

export function resetNotes() {  // out of the meeting: its notes must not show in the next one
  clearTimeout(timer);
  editor.innerHTML = "";
  dirty = false; waiting = null; by = "";
  paint();
}
