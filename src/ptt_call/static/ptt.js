// Push-to-talk: Space key and on-screen button, heartbeat while pressed, queue button.
import { $, state, send } from "./state.js";
import { syncMic } from "./audio.js";

const down = () => { state.pressed = true; send("take"); };
const up = () => { state.pressed = false; send("release"); syncMic(false); };  // mute at once, do not wait for the server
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
