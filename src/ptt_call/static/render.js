// Draws a server snapshot: stage, roster, push-to-talk button, status line.
import { $, el, me, spaceHint, state, who } from "./state.js";
import { onLanguage, t } from "./i18n.js";
import { renderModeration } from "./moderation.js";
import { renderRoster } from "./roster.js";
import { renderStage } from "./stage.js";
import { renderBoardMode } from "./board_mode.js";
import { renderRecord } from "./record.js";
import { renderPoll } from "./poll.js";
import { renderAbout } from "./about.js";
import { renderAimeeAsk } from "./aimee_ask.js";
import { paintAvatar } from "./ui.js";
import { syncMic, micReady, micFailed } from "./audio.js";
import { duplexLabel, handLabel, renderDuplex } from "./duplex.js";
import { WAITING_MS } from "./ptt.js";
import { shouldBlink, syncVoice } from "./voice.js";

const MSG = {  // what to tell the person about an event, by message key
  lost: "msg.lost",
  denied: "msg.denied",
  skipped: "msg.skipped",
  expired: "msg.expired",
  cut: "msg.cut",
  forbidden: "msg.forbidden",
  ended: "msg.ended",
  aimee: "msg.aimee",
  screen_stopped: "msg.screenStopped",
};
function talkLabel(m) {  // [words, only an instruction (those vanish once learned), longer description when the words are short, wordless: shown as the icon alone]
  if (m.duplex) return duplexLabel();
  const { holder, pending } = state.mine;
  const travelling = state.pressed && state.waitingSince && Date.now() - state.waitingSince > WAITING_MS;
  if (travelling && !holder && !pending) return [t("talk.waiting"), false, t("talk.waitingServer"), true];  // a slow link: the press is still travelling
  if (holder && state.pressed) {  // I hold the floor and my finger is (or just was) on the button (ADR 0019)
    if (micFailed()) return [t("talk.micProblemHold"), false];
    if (state.tail) return [t("talk.finishing"), false];
    return micReady() ? [t("talk.speakNow"), false] : [t("talk.waiting"), false, t("talk.waitingMic"), true];
  }
  if (pending) return [t("talk.yourTurn"), false];
  const waiting = !holder && (m.queue.length > 0 || m.pending);
  return waiting ? [t("talk.waiting"), false, t("talk.waitingQueue"), true] : [t("talk.hold") + spaceHint("hold"), true];
}

function renderPtt(m) {
  const { holder, pending, queued } = state.mine;
  const talking = m.duplex ? state.micOpen : holder && state.pressed;
  $("ptt").classList.toggle("talking", talking && micReady() && !micFailed());
  $("ptt").classList.toggle("preparing", talking && !micReady() && !micFailed());
  $("ptt").classList.toggle("aura", Boolean(m.duplex ? state.micOpen : state.pressed));  // pressed: the glow does not wait for the floor
  $("ptt").classList.toggle("turn", pending);
  const [words, instruction, description, wordless] = talkLabel(m);
  $("ptt").textContent = words;
  $("ptt").title = description || words;  // "Waiting…" on the button, what it is waiting for one hover or one screen reader away
  $("ptt").setAttribute("aria-label", description || words);
  $("ptt").classList.toggle("brief", Boolean(description));
  $("ptt").classList.toggle("learned", state.learned);
  $("ptt").classList.toggle("icon-only", state.learned && instruction);
  $("ptt").classList.toggle("wordless", Boolean(wordless));  // "Waiting…" is never shown: the words stay for screen readers and the tooltip (ADR 0078)
  $("ptt").classList.toggle("blink", shouldBlink(m));
  $("queue-count").textContent = m.queue.length || "";  // the number on the "Floor queue" tab (phones)
  const waiting = queued || pending;
  const label = handLabel(m.duplex, waiting);
  $("queue").setAttribute("aria-label", label);
  $("queue").title = label;
  $("queue").classList.toggle("raised", waiting);
}

function renderRules(m) {
  const { turn, claim } = m.limits;
  const rules = m.duplex
    ? [t("rules.open.all"), t("rules.open.talk"), t("rules.open.hand"), t("rules.open.back")]
    : [t("rules.floor.one"), t("rules.floor.turn", { turn }), t("rules.floor.claim", { claim }), t("rules.floor.mods")];
  $("rules-list").replaceChildren(...rules.map((text) => el("li", text)));
}

function renderHolder(m) {
  const waitingFor = m.pending ? t("holder.pending", { name: who(m.pending) }) : t("holder.nobody");
  $("holder").textContent = m.holder ? who(m.holder) : waitingFor;
  state.deadline = m.remaining == null ? null : performance.now() / 1000 + m.remaining;
  $("limits-info").textContent = t("limits.info", { turn: m.limits.turn, claim: m.limits.claim });
}

export function render(m) {
  if (m.type === "error") return;
  state.last = m;
  if (m.elapsed != null) callStart = performance.now() - m.elapsed * 1000;
  state.refresh = () => renderPtt(m);
  state.mine = { holder: m.holder === me(), pending: m.pending === me(), queued: m.queue.includes(me()) };
  if (m.user === me() && (m.type === "granted" || m.type === "denied")) state.waitingSince = null;  // answered
  renderHolder(m);
  renderRules(m);
  renderStage(m);
  renderDuplex(m);
  renderBoardMode(m);
  renderRecord(m);
  renderPoll(m);
  renderAbout(m);
  renderAimeeAsk(m);
  renderRoster(m);
  paintAvatar($("me-avatar"), me()).hidden = false;
  renderPtt(m);
  renderModeration(m);
  syncMic(m.duplex ? state.micOpen : state.mine.holder);
  syncVoice();
  const own = m.user === me();
  const key = m.type === "ended" ? MSG.ended : own && MSG[m.type];  // `ended` is for everyone
  $("status").textContent = state.mine.pending ? t("status.yourTurn") : key ? t(key) : "";
}

let callStart = 0;  // performance.now() at the meeting's start, derived from the server's `elapsed`

function clock() {
  if (!state.last) return;
  const s = Math.floor((performance.now() - callStart) / 1000), two = (n) => String(n).padStart(2, "0");
  $("call-clock").textContent = `${two(Math.floor(s / 60))}:${two(s % 60)}`;
}

export function startTimer() {
  setInterval(() => {
    clock();
    const left = state.deadline == null ? null : Math.max(0, state.deadline - performance.now() / 1000).toFixed(0);
    $("timer").textContent = left == null ? "" : t(state.mine.pending ? "timer.toTake" : "timer.left", { left });
  }, 250);
}

onLanguage(() => state.last && render(state.last));  // the whole meeting is redrawn in the new language, nobody leaves the call
