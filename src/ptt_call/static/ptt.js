// Push-to-talk: Space key and on-screen button, heartbeat while pressed, queue button.
import { $, state, send } from "./state.js";
import { syncMic } from "./audio.js";

// After letting go, keep the floor and the microphone this long: the last words are still in flight (ADR 0019).
const TAIL_MS = 600;

function finish() {
  state.tail = null;
  state.pressed = false;
  send("release");
  syncMic(false);
  state.refresh();
}

function down() {
  if (state.tail) { clearTimeout(state.tail); state.tail = null; return state.refresh(); }  // pressed again: still talking
  state.pressed = true;
  send("take");
}

function up() {
  if (!state.pressed || state.tail) return;  // not holding anything, or already finishing
  state.tail = setTimeout(finish, TAIL_MS);
  state.refresh();
}
const isSpace = (e) => e.code === "Space" && e.target.tagName !== "INPUT";

$("ptt").onpointerdown = down;
$("ptt").onpointerup = $("ptt").onpointerleave = up;
setInterval(() => state.pressed && send("beat"), 1000);  // server drops the floor if these stop (ADR 0008)
addEventListener("blur", () => state.pressed && up());  // keyup never arrives once the window loses focus
$("queue").onclick = (e) => {
  send(state.mine.queued || state.mine.pending ? "cancel" : "queue");
  e.currentTarget.blur();
};
addEventListener("keydown", (e) => { if (isSpace(e)) { e.preventDefault(); if (!e.repeat) down(); } });
addEventListener("keyup", (e) => { if (isSpace(e)) { e.preventDefault(); up(); } });
