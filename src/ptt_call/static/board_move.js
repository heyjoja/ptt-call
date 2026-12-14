// Dragging shapes and texts around the whiteboard (ADR 0083): not pen strokes or straight lines. The shape follows the pointer here
// at once; on release one message tells everybody how far it went, and the server answers with where it really is.
import { send } from "./state.js";
import { board, rebuild } from "./board_state.js";
import { RECT, inside } from "./board_shapes.js";

let held = null, queued = false;  // what is being dragged: its id, where it was grabbed and where it started

const topmost = (x, y) => [...board.strokes.values()].reverse().find((stroke) => stroke.kind >= RECT && inside(stroke, x, y));  // RECT, CIRCLE, TEXT; the one on top first

export const canGrab = (x, y) => Boolean(topmost(x, y));
export const holding = () => held?.id;

export function grab(x, y) {
  const stroke = topmost(x, y);
  if (stroke) held = { id: stroke.id, x, y, start: [...stroke.points], dx: 0, dy: 0 };
  return Boolean(stroke);
}

export function drag(x, y) {
  const stroke = held && board.strokes.get(held.id);
  if (!stroke) return;
  held.dx = x - held.x; held.dy = y - held.y;
  stroke.points = held.start.map((value, i) => value + (i % 2 ? held.dy : held.dx));
  if (queued) return;
  queued = true;
  requestAnimationFrame(() => { queued = false; rebuild(); });  // many moves in one frame cost one redraw
}

export function drop() {
  if (held && (held.dx || held.dy)) send("wb_move", { id: held.id, dx: held.dx, dy: held.dy });
  held = null;
}
