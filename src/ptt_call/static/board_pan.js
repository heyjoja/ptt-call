// Moving and zooming (ADR 0049, 0050): hold Command (or Ctrl) and drag to move, scroll to zoom; two fingers move and pinch.
import { $ } from "./state.js";
import { W, moveView, view, zoomAt } from "./board_state.js";

const canvas = $("board-canvas");
const fingers = new Map();  // touch pointer id -> [x, y]
let drag = null, moving = false, mid = null, span = 0;  // mouse drag position; two fingers are (or were) moving the board; their midpoint and distance

export const panKey = (event) => event.metaKey || event.ctrlKey;
const centre = () => { const all = [...fingers.values()]; return [(all[0][0] + all[1][0]) / 2, (all[0][1] + all[1][1]) / 2]; };
const distance = () => { const [a, b] = [...fingers.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]); };
function shift(dx, dy) {  // a drag of dx pixels moves the board the other way, in board units
  const k = W / view.zoom / canvas.getBoundingClientRect().width;
  moveView(view.x - dx * k, view.y - dy * k);
}
function zoom(factor, x, y) {  // keeps the point under (x, y) still
  const box = canvas.getBoundingClientRect();
  zoomAt(factor, (x - box.left) / box.width, (y - box.top) / box.height);
}

// Each returns true when the event was about moving, so the drawing code leaves it alone.
export function panDown(event, cancelDraft) {
  if (event.pointerType === "touch") {
    fingers.set(event.pointerId, [event.clientX, event.clientY]);
    if (fingers.size === 2) { cancelDraft(); moving = true; mid = centre(); span = distance(); }  // the first finger may have started a stroke
    return moving;
  }
  if (!panKey(event)) return false;
  drag = [event.clientX, event.clientY];
  canvas.classList.add("grabbing");
  return true;
}

export function panMove(event) {
  if (drag) { shift(event.clientX - drag[0], event.clientY - drag[1]); drag = [event.clientX, event.clientY]; return true; }
  if (event.pointerType !== "touch" || !fingers.has(event.pointerId)) return false;
  fingers.set(event.pointerId, [event.clientX, event.clientY]);
  if (moving && fingers.size === 2) {
    const next = centre(), apart = distance();
    shift(next[0] - mid[0], next[1] - mid[1]);
    if (span) zoom(apart / span, next[0], next[1]);  // fingers apart: closer; together: farther
    mid = next;
    span = apart;
  }
  return moving;
}

export function panUp(event) {
  fingers.delete(event.pointerId);
  const was = moving || drag !== null;
  if (!fingers.size) moving = false;  // a finger left behind does not start a stroke: wait until all are up
  drag = null;
  canvas.classList.remove("grabbing");
  return was;
}

const ready = (on) => canvas.classList.toggle("pan-ready", on);  // the pointer becomes an open hand
document.addEventListener("keydown", (event) => { if (panKey(event)) ready(true); });
document.addEventListener("keyup", (event) => { if (!panKey(event)) ready(false); });
window.addEventListener("blur", () => ready(false));
canvas.addEventListener("contextmenu", (event) => event.preventDefault());  // Ctrl+click is a right click on a Mac

// Command (or Ctrl) and the wheel: back is farther, forward is closer, as in a map. A trackpad pinch arrives as Ctrl + wheel.
canvas.addEventListener("wheel", (event) => {
  if (!panKey(event)) return;
  event.preventDefault();
  zoom(Math.exp(-event.deltaY * (event.ctrlKey ? 0.01 : 0.002)), event.clientX, event.clientY);
}, { passive: false });
