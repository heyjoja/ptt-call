// Participants as tiles and the floor queue as cards. Each list item starts with a plain text label
// (what the tests and screen readers read); the pictures and badges come after it.
import { $, el, me, state, who } from "./state.js";
import { memberActions, queueActions } from "./moderation.js";
import { avatar, hue } from "./ui.js";
import { signalIcon } from "./signal.js";
import { t } from "./i18n.js";
import { handIcon, starIcon } from "./icons.js";
import { videoOf } from "./camera.js";
import { screenOf } from "./share.js";
import { ringOf } from "./ring.js";
import { aside } from "./board_mode.js";
import "./paint.js";  // the wet paint behind the main panel draws itself (ADR 0092, 0095)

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

const isGuest = (m, u) => (m.guests || []).includes(u);  // in the call right now
const twoPeople = (m, u) => m.members.length === 2 && m.members.includes(me()) && m.members.includes(u);  // two people: the other one fills the panel (ADR 0062)
const spotlight = (m, u) => !aside(m) && u !== me() && twoPeople(m, u);  // no spotlight while the people are in the right panel

const placeSpotlight = (m) => { document.body.dataset.spotlight = m.members.some((u) => spotlight(m, u)) ? "on" : "off"; };

function placeCards() {  // how tall the cards at the bottom left are, so a poll can end above them instead of under them (ADR 0073)
  const tiles = [...document.querySelectorAll(".main-scroll .roster .tile:not(.spot)")];
  document.querySelector(".main").style.setProperty("--cards", `${Math.max(0, ...tiles.map((tile) => tile.offsetHeight))}px`);
}
addEventListener("resize", placeCards);

let spotInfo = [];

const agentNames = (m) => [...new Set([...(m.reserved || []), ...(m.guests || [])])];  // every voice agent of this meeting, there or not (ADR 0066)

function agentDot(m, u) {  // yellow: on standby, she comes when a moderator calls her; green: she is in the call answering
  const on = isGuest(m, u), words = t(on ? "agent.active" : "agent.standby", { name: u });
  const dot = el("span", "", { className: `agent-dot ${on ? "live" : "standby"}`, title: words });
  dot.setAttribute("role", "img");
  dot.setAttribute("aria-label", words);
  return dot;
}

function row(className, children) {
  const node = el("div", "", { className });
  node.append(...children);
  return node;
}

function tile(m, u) {
  const code = stateOf(m, u), role = ROLE[m.roles[u]] && t(ROLE[m.roles[u]]), state = code && t(STATE[code]);
  const label = who(u) + (role ? ` (${role})` : "") + (state ? ` (${state})` : "");  // e.g. "you (main moderator) (speaking)"
  const agent = agentNames(m).includes(u), badges = [role && roleBadge(m.roles[u], role), state && stateBadge(code, state), agent && agentDot(m, u)];
  const info = [el("span", who(u), { className: "pill" }), row("tags", badges.filter(Boolean)), ...(agent ? [] : [signalIcon(u)])];  // a voice agent has no connection to measure
  const spot = spotlight(m, u);
  if (spot) spotInfo = info;  // the spotlight's name, badges and signal go up next to the link button (ADR 0062)
  const art = row("art", [...(spot ? [] : [ringOf()]), avatar(u), ...(spot ? [] : info)]);
  const video = screenOf(u) || videoOf(u);  // a shared screen is shown in place of the camera, and of the initials
  if (video) { art.prepend(video); art.classList.add("has-video"); }
  const li = el("li", "", { className: "tile " + code, tabIndex: 0 });
  li.dataset.user = u;
  li.title = u === me() ? `${u} (${t("you")})` : u;  // who is this card? the name in full, on hover (ADR 0064)
  li.style.setProperty("--hue", hue(u));
  li.classList.toggle("picked", u === picked);
  li.classList.toggle("spot", spot);
  li.append(el("span", label, { className: "sr-only" }), art);
  if (!aside(m)) {  // the classic view: the actions sit in the tile
    const actions = memberActions(m, u);
    if (actions.length) li.append(row("actions", actions));
    return li;
  }
  li.onclick = () => pick(u === picked ? null : u);
  li.onkeydown = (event) => { if (event.key === "Enter") li.onclick(); };  // never Space: that is push-to-talk
  return li;
}

// A circle shows only initials; clicking it opens a card with the full name and what a moderator can do (ADR 0046).
let picked = null;
function pick(user) {
  picked = user;
  if (state.last) renderRoster(state.last);
}

function renderPerson(m) {
  if (!aside(m) || !m.members.includes(picked)) picked = null;
  $("person").hidden = !picked;
  if (!picked) return;
  const role = ROLE[m.roles[picked]];
  $("person-name").textContent = who(picked);
  $("person-role").textContent = role ? t(role) : "";
  $("person-actions").replaceChildren(...memberActions(m, picked));
}

function card(m, u, position) {
  const li = el("li", "", { className: "qcard" });
  li.append(el("span", who(u), { className: "who" }), avatar(u), el("span", `#${position + 1}`, { className: "pos" }), ...queueActions(m, u, position));
  return li;
}

export function renderRoster(m) {
  const first = m.members.includes(me()) ? [me()] : [];  // always: you, then the voice agents, then everybody else (ADR 0052)
  const everyone = [...first, ...agentNames(m), ...m.members.filter((u) => u !== me())];
  spotInfo = [];
  $("members").replaceChildren(...everyone.map((u) => tile(m, u)));
  $("queue-list").replaceChildren(...m.queue.map((u, i) => card(m, u, i)));
  $("count").textContent = m.members.length + (m.guests || []).length;  // a voice agent counts only while she is in the call
  $("spot-info").replaceChildren(...spotInfo);
  placeSpotlight(m);
  placeCards();
  renderPerson(m);
}

$("members").addEventListener("wheel", (event) => {  // a mouse wheel scrolls the row of cards sideways (ADR 0079)
  const row = event.currentTarget;
  if (row.scrollWidth <= row.clientWidth || event.deltaX || !event.deltaY) return;  // nothing to scroll, or the touchpad already scrolls sideways
  row.scrollLeft += event.deltaY;
  event.preventDefault();
}, { passive: false });
