// Draws a server snapshot: floor state, lists, push-to-talk button, status line.
import { $, me, state, el } from "./state.js";
import { renderModeration, memberActions, queueActions } from "./moderation.js";
import { syncMic, micReady, micFailed } from "./audio.js";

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

function talkLabel(m) {
  const { holder, pending } = state.mine;
  if (holder && state.pressed) {  // I hold the floor and my finger is (or just was) on the button (ADR 0019)
    if (micFailed()) return "Microphone problem: let go and try again";
    return state.tail ? "Finishing…" : micReady() ? "Speak now" : "Wait…";
  }
  if (pending) return "Your turn: hold to talk";
  const waiting = !holder && (m.queue.length > 0 || m.pending);
  return waiting ? "Waiting for the queue" : "Hold to talk (or hold Space)";
}

function renderPtt(m) {
  const { holder, pending, queued } = state.mine;
  const talking = holder && state.pressed;
  $("ptt").classList.toggle("talking", talking && micReady() && !micFailed());
  $("ptt").classList.toggle("preparing", talking && !micReady() && !micFailed());
  $("ptt").classList.toggle("turn", pending);
  $("ptt").textContent = talkLabel(m);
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
  state.last = m;
  state.refresh = () => renderPtt(m);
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
