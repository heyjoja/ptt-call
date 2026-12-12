// Draws a server snapshot: floor state, lists, push-to-talk button, status line.
import { $, me, state, el } from "./state.js";
import { renderModeration, memberActions, queueActions } from "./moderation.js";
import { syncMic } from "./audio.js";

const MSG = {
  lost: "Connection lost: your turn ended.",
  denied: "Floor is busy: press “Request the floor” to join the queue.",
  skipped: "Turn skipped.",
  expired: "Turn over.",
  cut: "A moderator took the floor away.",
  forbidden: "Only moderators can do that.",
  ended: "The main moderator ended the meeting.",
};
const ROLE = { main: " (main moderator)", moderator: " (moderator)" };
const who = (u) => (u === me() ? "you" : u);

function mark(m, u) {
  if (u === m.holder) return " (speaking)";
  if (u === m.pending) return " (taking the turn)";
  return m.queue.includes(u) ? " (waiting)" : "";
}

function item(text, buttons) {
  const li = el("li", text);
  li.append(...buttons);
  return li;
}

function renderLists(m) {
  $("queue-list").replaceChildren(...m.queue.map((u, i) => item(who(u), queueActions(m, u, i))));
  const label = (u) => who(u) + (ROLE[m.roles[u]] || "") + mark(m, u);
  $("members").replaceChildren(...m.members.map((u) => item(label(u), memberActions(m, u))));
  $("count").textContent = m.members.length;
}

function renderPtt(m) {
  const { holder, pending, queued } = state.mine;
  const waiting = !holder && !pending && (m.queue.length > 0 || m.pending);
  $("ptt").classList.toggle("talking", holder);
  $("ptt").classList.toggle("turn", pending);
  $("ptt").textContent = pending ? "Your turn: hold to talk" : waiting ? "Waiting for the queue" : "Hold to talk (or hold Space)";
  $("queue").textContent = queued || pending ? "Leave the queue" : "Request the floor";
}

function renderHolder(m) {
  const waitingFor = m.pending ? `nobody (${who(m.pending)} must take the turn)` : "nobody";
  $("holder").textContent = m.holder ? who(m.holder) : waitingFor;
  state.deadline = m.remaining == null ? null : performance.now() / 1000 + m.remaining;
  $("limits-info").textContent = `Turn limit ${m.limits.turn} s · claim window ${m.limits.claim} s`;
}

export function render(m) {
  if (m.type === "error") return;
  state.mine = { holder: m.holder === me(), pending: m.pending === me(), queued: m.queue.includes(me()) };
  renderHolder(m);
  renderLists(m);
  renderPtt(m);
  renderModeration(m);
  syncMic(state.mine.holder);
  const own = m.user === me();
  const note = m.type === "ended" ? MSG.ended : own && MSG[m.type];  // `ended` is for everyone
  $("status").textContent = state.mine.pending ? "Your turn! Hold Space (or the button) to talk." : note || "";
}

export function startTimer() {
  setInterval(() => {
    const left = state.deadline == null ? null : Math.max(0, state.deadline - performance.now() / 1000).toFixed(0);
    $("timer").textContent = left == null ? "" : state.mine.pending ? `— ${left}s to take the turn` : `${left}s left`;
  }, 250);
}
