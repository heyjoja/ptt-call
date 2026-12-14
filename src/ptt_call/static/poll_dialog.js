// The pop-up where a moderator writes a poll (ADR 0073): a question, as many options as they want, and whether people may change their vote.
import { $, el, send } from "./state.js";
import { t } from "./i18n.js";

const dialog = $("poll-dialog"), list = $("poll-options"), MIN = 2, MAX = 12;

function sync() {  // an option can be removed while more than two stay; another can be added until twelve
  const rows = [...list.children];
  rows.forEach((row) => { row.querySelector("button").disabled = rows.length <= MIN; });
  $("poll-add").disabled = rows.length >= MAX;
}

function addOption() {
  const row = el("li", "", { className: "poll-row" });
  const input = el("input", "", { type: "text", maxLength: 80, placeholder: t("poll.option", { n: list.children.length + 1 }) });
  const remove = el("button", "✕", { type: "button", className: "ghost", title: t("poll.remove") });
  remove.setAttribute("aria-label", t("poll.remove"));
  remove.onclick = () => { row.remove(); sync(); };
  row.append(input, remove);
  list.append(row);
  sync();
  return input;
}

export function openPollDialog(replaces) {
  $("poll-question").value = "";
  $("poll-change").checked = false;
  $("poll-error").textContent = "";
  $("poll-replaces").hidden = !replaces;
  list.replaceChildren();
  addOption(); addOption();
  dialog.showModal();
  $("poll-question").focus();
}

$("poll-add").onclick = () => addOption().focus();
$("poll-cancel").onclick = () => dialog.close();

$("poll-form").onsubmit = (event) => {
  event.preventDefault();
  const question = $("poll-question").value.trim();
  const options = [...list.querySelectorAll("input")].map((input) => input.value.trim()).filter(Boolean);
  if (!question || options.length < MIN) return void ($("poll-error").textContent = t("poll.error"));
  send("poll_open", { question, options, allow_change: $("poll-change").checked });
  dialog.close();
};
