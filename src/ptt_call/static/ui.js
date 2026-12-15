// Look-and-feel helpers (ADR 0020): avatars, the lobby/meeting switch, the connection chip, sharing the link.
import { stopChecks } from "./devices.js";
import { closeAimeeAsk } from "./aimee_ask.js";
import { clearAbout } from "./about.js";
import { resetPoll } from "./poll.js";
import { resetNotes } from "./notes.js";
import { renderBoardMode } from "./board_mode.js";
import { renderRecord } from "./record.js";
import { setTab } from "./tabs.js";
import { clearSession } from "./session.js";
import { $, state } from "./state.js";
import { lang, onLanguage, t } from "./i18n.js";
import { keepAwake } from "./wakelock.js";

export const initials = (name) => name.trim().split(/\s+/).slice(0, 2).map((word) => [...word][0]).join("").toUpperCase();
export const hue = (name) => [...name].reduce((h, c) => (h * 31 + c.codePointAt(0)) % 360, 7);  // a stable color per name

export function paintAvatar(node, name) {
  node.textContent = initials(name);
  node.style.setProperty("--hue", hue(name));
  node.dataset.user = name;  // so a pulse for this person finds every picture of them
  node.classList.toggle("speaking-now", state.speaking.has(name));
  node.classList.remove("empty");
  return node;
}

export const avatar = (name) => paintAvatar(Object.assign(document.createElement("span"), { className: "avatar" }), name);
export const setMode = (mode) => { $("lobby").dataset.mode = mode; };  // "choose" (join or create) or "create" (the rules form)
// A popup for a refusal that needs the person's attention; OK closes it and puts the cursor on the code.
let missing = null;  // the code of the meeting the notice is about
export const showNotice = (text, code) => { $("notice-text").textContent = text; missing = code || null; $("notice").showModal(); };
$("notice-ok").onclick = () => {
  $("notice").close();
  if (missing) {  // a meeting that does not exist: its address and its saved place go, so the notice never comes back (ADR 0082)
    clearSession(missing);
    $("room").value = "";
    history.replaceState(null, "", "/" + location.search);
    missing = null;
  }
  $("room").focus();
};
export function showView(view) {  // "lobby" (join form) or "live" (the meeting)
  const was = document.body.dataset.view;
  document.body.dataset.view = view;
  if (view === "lobby" && was === "live" && state.last) history.replaceState(null, "", "/" + location.search);  // out of a meeting that was entered: its code does not stay in the address (a link that failed keeps its address)
  keepAwake(view === "live");
  if (view !== "lobby") stopChecks();  // the devices are let go once the call is entered
  if (view !== "lobby") return;
  state.last = null;  // nothing of the last meeting is kept
  closeAimeeAsk();
  clearAbout();
  resetPoll();  // nothing of the meeting is left on the page: not its poll, its notes, its whiteboard mode or its tab
  resetNotes();
  renderBoardMode({ board: false, roles: {} });
  renderRecord({ roles: {} });
  setTab("meeting");
  if ($("poll-dialog").open) $("poll-dialog").close();  // and no pop-up is left over
  $("spot-info").replaceChildren();  // nothing of the meeting stays hanging once you are out of it
  $("toast").hidden = true;
  document.body.dataset.spotlight = "off";
}

export function setChip(kind) {
  const chip = $("live-chip");
  chip.dataset.kind = kind;
  chip.textContent = kind === "live" ? t("chip.live") : kind === "away" ? t("chip.away") : "";
}

export async function shareLink() {
  const button = $("share"), text = $("share-text");
  try { await navigator.clipboard.writeText(location.href); }
  catch { return prompt(t("share.prompt"), location.href); }  // clipboard blocked: let the person copy it
  text.textContent = t("share.copied"); button.dataset.done = "1";  // icon only: the check is drawn in CSS, the words stay for screen readers
  setTimeout(() => { text.textContent = t("share"); delete button.dataset.done; }, 2000);
}

const paintDate = () => {  // only the day and the short month ("13 Dic"): the date is small print beside the title
  const now = new Date(), month = now.toLocaleDateString(lang(), { month: "short" }).replace(/\.$/, "");
  $("today").textContent = $("stage-date").textContent = `${now.getDate()} ${month.charAt(0).toUpperCase()}${month.slice(1)}`;
};
paintDate();
onLanguage(() => { paintDate(); setChip($("live-chip").dataset.kind); });
$("share").onclick = shareLink;
