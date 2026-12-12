// Participants as tiles and the floor queue as cards. Each list item starts with a plain text label
// (what the tests and screen readers read); the pictures and badges come after it.
import { $, el, who } from "./state.js";
import { memberActions, queueActions } from "./moderation.js";
import { avatar, hue } from "./ui.js";

const ROLE = { main: "main moderator", moderator: "moderator" };

function stateOf(m, u) {
  if (u === m.holder) return "speaking";
  if (u === m.pending) return "taking the turn";
  return m.queue.includes(u) ? "waiting" : "";
}

function row(className, children) {
  const node = el("div", "", { className });
  node.append(...children);
  return node;
}

function tile(m, u) {
  const state = stateOf(m, u), role = ROLE[m.roles[u]];
  const label = who(u) + (role ? ` (${role})` : "") + (state ? ` (${state})` : "");  // e.g. "you (main moderator) (speaking)"
  const badges = [role && el("span", role, { className: "badge" }), state && el("span", state, { className: "state" })];
  const art = row("art", [avatar(u), row("tags", badges.filter(Boolean)), el("span", who(u), { className: "pill" })]);
  const li = el("li", "", { className: "tile " + state.split(" ")[0] });
  li.style.setProperty("--hue", hue(u));
  li.append(el("span", label, { className: "sr-only" }), art);
  const actions = memberActions(m, u);
  if (actions.length) li.append(row("actions", actions));
  return li;
}

function card(m, u, position) {
  const li = el("li", "", { className: "qcard" });
  li.append(el("span", who(u), { className: "who" }), avatar(u), el("span", `#${position + 1}`, { className: "pos" }), ...queueActions(m, u, position));
  return li;
}

export function renderRoster(m) {
  $("members").replaceChildren(...m.members.map((u) => tile(m, u)));
  $("queue-list").replaceChildren(...m.queue.map((u, i) => card(m, u, i)));
  $("count").textContent = m.members.length;
}
