// Polls (ADR 0073): the moderator's poll becomes the spotlight for everybody, a live bar chart. Votes are secret: this page sends
// its option with a ballot (a secret only this browser keeps) and gets back only the counts. Who voted for what is known to nobody,
// so this page remembers its own choice, on this device only, to show it to its owner.
import { $, el, me, send, state } from "./state.js";
import { t } from "./i18n.js";
import { setTab } from "./tabs.js";
import { openPollDialog } from "./poll_dialog.js";

const view = $("poll-view");
let you = { id: null, voted: false }, asked = null, pending = null;  // my vote as the server says, the poll I asked about, the vote in flight
const isMod = (m) => ["main", "moderator"].includes(m.roles[me()]);
const STATUS = { open: "poll.status.open", closed: "poll.status.closed" };  // the words, by message key
const key = (poll) => `ptt-ballot:${poll.id}:${poll.question}`;

function mine(poll) { try { return JSON.parse(localStorage.getItem(key(poll))); } catch { return null; } }
function remember(poll, saved) { try { localStorage.setItem(key(poll), JSON.stringify(saved)); } catch { /* a private window: the choice is just not remembered */ } }

function vote(poll, option) {
  const ballot = mine(poll)?.ballot || crypto.randomUUID().replaceAll("-", "");
  pending = { poll, option, ballot };
  send("poll_vote", { option, ballot });
}

export function gotYou(m) {  // the server's answer to my vote, or to "have I voted?"
  you = { id: m.id, voted: m.voted };
  if (pending && m.result === "ok") remember(pending.poll, { ballot: pending.ballot, option: pending.option });
  pending = null;
  if (state.last) renderPoll(state.last);
}

function bar(percent) {
  const track = el("span", "", { className: "poll-bar" }), fill = el("i", "");
  fill.style.width = `${percent}%`;
  track.append(fill);
  return track;
}

function option(poll, i) {
  const count = poll.counts[i], percent = poll.total ? Math.round((count / poll.total) * 100) : 0;
  const button = el("button", "", { type: "button", className: "poll-option", title: t("tip.pollOption", { option: poll.options[i] }) });
  button.disabled = poll.status !== "open" || (you.voted && !poll.allow_change);
  button.classList.toggle("mine", mine(poll)?.option === i);  // the only place a choice is shown: to its owner
  button.append(el("span", poll.options[i], { className: "poll-label" }), bar(percent), el("span", `${count} · ${percent}%`, { className: "poll-count" }));
  button.onclick = () => vote(poll, i);
  return button;
}

function note(poll) {
  const saved = mine(poll);
  if (poll.status !== "open") return t("poll.closedNote");
  if (!you.voted) return t("poll.pick");
  const base = saved ? t("poll.you", { option: poll.options[saved.option] ?? "" }) : t("poll.youNoChoice");
  return poll.allow_change ? `${base} ${t("poll.canChange")}` : base;
}

function buttons(poll) {  // only a moderator sees these
  const make = (label, tip, action) => Object.assign(el("button", label, { type: "button", className: "ghost", title: t(tip) }), { onclick: action });
  return poll.status === "open"
    ? [make(t("poll.close"), "tip.pollClose", () => send("poll_close"))]
    : [make(t("poll.new"), "tip.pollNew", () => openPollDialog(false)), make(t("poll.hide"), "tip.pollHide", () => send("poll_hide"))];
}

function content(m, poll) {
  const votes = poll.total === 1 ? t("poll.vote1") : t("poll.votes", { n: poll.total });
  const head = el("div", "", { className: "poll-head" });
  head.append(el("h2", poll.question), el("span", t(STATUS[poll.status]), { className: `poll-status ${poll.status}` }));
  const list = el("div", "", { className: "poll-options" });
  list.append(...poll.options.map((_, i) => option(poll, i)));
  const foot = el("div", "", { className: "poll-foot" });
  foot.append(el("p", votes, { className: "poll-total" }), el("p", note(poll), { className: "poll-note" }), ...(isMod(m) ? [el("div", "", { className: "poll-actions" })] : []));
  foot.querySelector(".poll-actions")?.append(...buttons(poll));
  return [head, list, foot];
}

function leave(was) {  // the poll is gone: a phone on its tab goes back
  if (was && document.body.dataset.tab === "poll") setTab(document.body.dataset.board === "on" ? "board" : "meeting");
}

export function renderPoll(m) {
  const poll = m.poll, was = document.body.dataset.poll === "on";
  document.body.dataset.poll = poll ? "on" : "off";
  $("poll-open").hidden = !isMod(m);
  if (!poll) { view.replaceChildren(); asked = null; return leave(was); }
  if (poll.id !== asked) { asked = poll.id; you = { id: poll.id, voted: false }; send("poll_me"); }
  view.replaceChildren(...content(m, poll));
  if (!was) setTab("poll");  // a phone opens on the poll, as it does on the board
}

$("poll-open").onclick = () => openPollDialog(document.body.dataset.poll === "on" && state.last?.poll?.status === "open");

export function resetPoll() {  // out of the meeting: the poll's page goes with it
  view.replaceChildren();
  document.body.dataset.poll = "off";
  asked = null; pending = null; you = { id: null, voted: false };
}
