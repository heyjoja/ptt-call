// Participants as tiles and the floor queue as cards. Each list item starts with a plain text label
// (what the tests and screen readers read); the pictures and badges come after it.
import { $, el, who } from "./state.js";
import { memberActions, queueActions } from "./moderation.js";
import { avatar, hue } from "./ui.js";
import { signalIcon } from "./signal.js";
import { t } from "./i18n.js";
import { handIcon, starIcon } from "./icons.js";

const ROLE = { main: "role.main", moderator: "role.moderator" };
const STATE = { speaking: "state.speaking", pending: "state.pending", hand: "state.hand", waiting: "state.waiting" };

function stateOf(m, u) {  // a code, never the words: it becomes a CSS class and the words change with the language
  if (u === m.holder) return "speaking";
  if (u === m.pending) return "pending";
  return m.queue.includes(u) ? (m.duplex ? "hand" : "waiting") : "";
}

const HAND_STATES = new Set(["hand", "waiting", "pending"]);  // a hand is drawn, not written: the words stay for screen readers

function iconBadge(className, words, icon) {
  const badge = el("span", "", { className, title: words });
  badge.setAttribute("role", "img");
  badge.setAttribute("aria-label", words);
  badge.append(icon);
  return badge;
}

function stateBadge(code, words) {
  if (!HAND_STATES.has(code)) return el("span", words, { className: "state" });
  return iconBadge("state icon", words, handIcon());
}

function roleBadge(kind, words) {  // a star, never words: gold and filled for the main moderator, an outline for the others
  return iconBadge(`badge icon role-${kind}`, words, starIcon());
}

function row(className, children) {
  const node = el("div", "", { className });
  node.append(...children);
  return node;
}

function tile(m, u) {
  const code = stateOf(m, u), role = ROLE[m.roles[u]] && t(ROLE[m.roles[u]]), state = code && t(STATE[code]);
  const label = who(u) + (role ? ` (${role})` : "") + (state ? ` (${state})` : "");  // e.g. "you (main moderator) (speaking)"
  const badges = [role && roleBadge(m.roles[u], role), state && stateBadge(code, state)];
  const art = row("art", [avatar(u), row("tags", badges.filter(Boolean)), el("span", who(u), { className: "pill" }), signalIcon(u)]);
  const li = el("li", "", { className: "tile " + code });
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
