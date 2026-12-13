// Look-and-feel helpers (ADR 0020): avatars, the lobby/meeting switch, the connection chip, sharing the link.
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
export const showNotice = (text) => { $("notice-text").textContent = text; $("notice").showModal(); };
$("notice-ok").onclick = () => { $("notice").close(); $("room").focus(); };
export const showView = (view) => { document.body.dataset.view = view; keepAwake(view === "live"); };  // "lobby" (join form) or "live" (the meeting)

export function setChip(kind) {
  const chip = $("live-chip");
  chip.dataset.kind = kind;
  chip.textContent = kind === "live" ? t("chip.live") : kind === "away" ? t("chip.away") : "";
}

export async function shareLink() {
  const button = $("share");
  try { await navigator.clipboard.writeText(location.href); }
  catch { return prompt(t("share.prompt"), location.href); }  // clipboard blocked: let the person copy it
  button.textContent = t("share.copied");
  setTimeout(() => { button.textContent = t("share"); }, 2000);
}

const paintDate = () => {  // only the day and the short month ("13 Dic"): the date is small print beside the title
  const now = new Date(), month = now.toLocaleDateString(lang(), { month: "short" }).replace(/\.$/, "");
  $("today").textContent = $("stage-date").textContent = `${now.getDate()} ${month.charAt(0).toUpperCase()}${month.slice(1)}`;
};
paintDate();
onLanguage(() => { paintDate(); setChip($("live-chip").dataset.kind); });
$("share").onclick = shareLink;
