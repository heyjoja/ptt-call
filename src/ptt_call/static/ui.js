// Look-and-feel helpers (ADR 0020): avatars, the lobby/meeting switch, the connection chip, sharing the link.
import { $ } from "./state.js";

export const initials = (name) => name.trim().split(/\s+/).slice(0, 2).map((word) => [...word][0]).join("").toUpperCase();
export const hue = (name) => [...name].reduce((h, c) => (h * 31 + c.codePointAt(0)) % 360, 7);  // a stable color per name

export function paintAvatar(node, name) {
  node.textContent = initials(name);
  node.style.setProperty("--hue", hue(name));
  node.classList.remove("empty");
  return node;
}

export const avatar = (name) => paintAvatar(Object.assign(document.createElement("span"), { className: "avatar" }), name);
export const setMode = (mode) => { $("lobby").dataset.mode = mode; };  // "choose" (join or create) or "create" (the rules form)
// A popup for a refusal that needs the person's attention; OK closes it and puts the cursor on the code.
export const showNotice = (text) => { $("notice-text").textContent = text; $("notice").showModal(); };
$("notice-ok").onclick = () => { $("notice").close(); $("room").focus(); };
export const showView = (view) => { document.body.dataset.view = view; };  // "lobby" (join form) or "live" (the meeting)

export function setChip(kind) {
  const chip = $("live-chip");
  chip.dataset.kind = kind;
  chip.textContent = kind === "live" ? "Live" : "Reconnecting…";
}

export async function shareLink() {
  const button = $("share"), label = button.textContent;
  try { await navigator.clipboard.writeText(location.href); }
  catch { return prompt("Copy this meeting link", location.href); }  // clipboard blocked: let the person copy it
  button.textContent = "Link copied";
  setTimeout(() => { button.textContent = label; }, 2000);
}

$("today").textContent = new Date().toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" });
$("share").onclick = shareLink;
