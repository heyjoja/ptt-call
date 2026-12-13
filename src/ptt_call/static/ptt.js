// Push-to-talk: Space key and on-screen button, heartbeat while pressed, queue button.
import { $, state, send } from "./state.js";
import { syncMic } from "./audio.js";
import { probe } from "./liveness.js";
import { isOpen, toggleMic } from "./duplex.js";
import { learn } from "./learned.js";
import { t } from "./i18n.js";

// After letting go, keep the floor and the microphone this long: the last words are still in flight (ADR 0019).
const TAIL_MS = 600;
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
  if (state.tail) { clearTimeout(state.tail); state.tail = null; return state.refresh(); }  // pressed again: still talking
  if (!send("take")) return lostPress();
  state.pressed = true;
  state.waitingSince = Date.now();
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
  state.tail = setTimeout(finish, TAIL_MS);
  state.refresh();
}
const isSpace = (e) => e.code === "Space" && e.target.tagName !== "INPUT";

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
