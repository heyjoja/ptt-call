// Push-to-talk: Space key and on-screen button, heartbeat while pressed, queue button.
import { $, state, send } from "./state.js";
import { syncMic, warmMic } from "./audio.js";
import { quietFor } from "./mic_level.js";
import { probe } from "./liveness.js";
import { isOpen, toggleMic } from "./duplex.js";
import { learn } from "./learned.js";
import { t } from "./i18n.js";

// After letting go the floor and the microphone are kept just long enough for the last words to get out (ADR 0019, 0078): at least
// TAIL_MIN_MS, and past that only while the person is still speaking (not quiet for QUIET_MS), never longer than TAIL_MAX_MS.
const TAIL_MIN_MS = 150, TAIL_MAX_MS = 600, QUIET_MS = 120, TAIL_STEP_MS = 30;
export const WAITING_MS = 700;  // after this long without an answer the button says it is still waiting

function finish() {
  state.tail = null;
  state.pressed = false;
  send("release");
  syncMic(false);
  state.refresh();
}

function down() {
  state.touched = true;  // the words on the button go away when they let go, not while the button is under their finger
  if (isOpen()) return toggleMic();  // open microphones: a tap, not a hold (ADR 0028)
  if (state.tail) { clearInterval(state.tail); state.tail = null; return state.refresh(); }  // pressed again: still talking
  if (!send("take")) return lostPress();
  state.pressed = true;
  state.waitingSince = Date.now();
  warmMic();  // the microphone opens while the server answers
  state.refresh();  // the glow shows at once, before the server has answered (ADR 0040)
  setTimeout(() => state.refresh(), WAITING_MS + 20);  // redraw the button if no answer has come by then
  probe();  // a press is the moment to find out the link is dead, not minutes later
}

function lostPress() {
  $("status").textContent = t("status.notConnected");
  navigator.vibrate?.([80, 60, 80]);
}

function up() {
  if (state.touched) learn();
  if (isOpen() || !state.pressed || state.tail) return;  // not holding anything, or already finishing
  const since = Date.now();
  state.tail = setInterval(() => {
    const waited = Date.now() - since;
    if (waited >= TAIL_MAX_MS || (waited >= TAIL_MIN_MS && quietFor() >= QUIET_MS)) { clearInterval(state.tail); finish(); }
  }, TAIL_STEP_MS);
  state.refresh();
}
const TYPING = new Set(["INPUT", "TEXTAREA", "SELECT"]);  // a field that takes words: its spaces are spaces (ADR 0123)
const isSpace = (e) => e.code === "Space" && !TYPING.has(e.target.tagName) && !e.target.isContentEditable;  // typing is not talking

$("ptt").onpointerdown = (event) => {
  try { event.currentTarget.setPointerCapture(event.pointerId); } catch { /* a synthetic event has no real pointer */ }  // the press survives a finger that drifts or a button that changes size
  down();
};
$("ptt").onpointerup = $("ptt").onpointerleave = $("ptt").onpointercancel = up;  // a phone can cancel a touch: no pointerup comes
$("ptt").oncontextmenu = (e) => e.preventDefault();  // a long press must not open a menu over the button
document.addEventListener("visibilitychange", () => document.visibilityState === "hidden" && state.pressed && up());
setInterval(() => state.pressed && send("beat"), 1000);  // server drops the floor if these stop (ADR 0008)
addEventListener("blur", () => state.pressed && up());  // keyup never arrives once the window loses focus
$("queue").onclick = (e) => {
  send(state.mine.queued || state.mine.pending ? "cancel" : "queue");
  e.currentTarget.blur();
};
addEventListener("keydown", (e) => { if (isSpace(e)) { e.preventDefault(); if (!e.repeat) down(); } });
addEventListener("keyup", (e) => { if (isSpace(e)) { e.preventDefault(); up(); } });
