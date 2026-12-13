// Drawing and erasing with the pointer (ADR 0044). Everything is sent in board units (1600 wide).
import { $, send } from "./state.js";
import { W, WIDTHS, board, fit, repaint, view } from "./board_state.js";
import { touches } from "./board_hit.js";
import "./board_tools.js";
import "./board_full.js";
import { panDown, panMove, panUp } from "./board_pan.js";

const canvas = $("board-canvas");
const FLUSH_MS = 50, CURSOR_MS = 40, MAX_NUMBERS = 1000;  // the server accepts 1024 numbers (512 points) per stroke
let drawing = null, flushing = null, lastCursor = 0, erasing = false;

function at(event) {  // where the pointer is on the board, whatever part of it this screen shows
  const box = canvas.getBoundingClientRect();
  return [Math.round(view.x + ((event.clientX - box.left) / box.width) * (W / view.zoom)), Math.round(view.y + ((event.clientY - box.top) / box.height) * (view.h / view.zoom))];
}

function cancelDraft() {  // a second finger arrived: that was not a stroke. Whatever others already saw is kept.
  if (!drawing) return;
  if (drawing.sent) { commit(); return repaint(); }
  clearTimeout(flushing);
  flushing = null;
  board.mine.pop();
  drawing = null;
  repaint();
}

function flush() {  // the pieces drawn since the last flush, for the others to watch live
  flushing = null;
  if (!drawing || drawing.points.length <= drawing.sent) return;
  const { points, sent, color, width } = drawing;
  send("wb_pts", { points: points.slice(sent), color, width });
  drawing.sent = points.length;
}

function commit() {
  flush();
  const { points, color, width } = drawing;
  if (!send("wb_stroke", { points, color, width })) board.mine.pop();  // not connected: nothing was drawn for anybody
  drawing = null;
}

function begin(x, y) {
  drawing = { points: [x, y], sent: 0, color: board.color, width: WIDTHS[board.width] };
  board.mine.push(drawing);
}

function extend(x, y) {
  const { points } = drawing, n = points.length;
  if (Math.hypot(x - points[n - 2], y - points[n - 1]) < 2) return;  // too close to matter
  points.push(x, y);
  flushing ||= setTimeout(flush, FLUSH_MS);
  if (points.length >= MAX_NUMBERS) { commit(); begin(x, y); }  // a very long line goes on as the next stroke
}

function erase(x, y) {
  for (const stroke of board.strokes.values()) {
    if (board.erasing.has(stroke.id) || !touches(stroke, x, y, view.zoom)) continue;
    board.erasing.add(stroke.id);
    send("wb_erase", { id: stroke.id });
  }
}

function shareMouse(x, y) {
  const now = performance.now();
  if (now - lastCursor < CURSOR_MS) return;
  lastCursor = now;
  send("cursor", { x, y });
}

canvas.addEventListener("pointerdown", (event) => {
  if (event.button > 0) return;
  canvas.setPointerCapture(event.pointerId);
  if (panDown(event, cancelDraft)) return;
  const [x, y] = at(event);
  if (board.tool === "eraser") { erasing = true; erase(x, y); } else begin(x, y);
  repaint();
});

canvas.addEventListener("pointermove", (event) => {
  if (panMove(event)) return;
  const [x, y] = at(event);
  shareMouse(x, y);
  if (erasing) erase(x, y);
  else if (drawing) { extend(x, y); repaint(); }
});

const finish = (event) => { if (panUp(event)) return; erasing = false; if (drawing) { commit(); repaint(); } };
canvas.addEventListener("pointerup", finish);
canvas.addEventListener("pointercancel", finish);

new ResizeObserver(([entry]) => { const { width, height } = entry.contentRect; if (width && height) fit(width, height); }).observe(canvas.closest(".board-area"));
