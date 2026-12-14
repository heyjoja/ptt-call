// Drawing and erasing with the pointer (ADR 0044). Everything is sent in board units (1600 wide).
import { $, send } from "./state.js";
import { W, WIDTHS, board, fit, repaint, view } from "./board_state.js";
import { touches } from "./board_hit.js";
import "./board_tools.js";
import "./board_full.js";
import { panDown, panMove, panUp } from "./board_pan.js";
import { CIRCLE, LINE, PEN, RECT, TEXT } from "./board_shapes.js";
import { t } from "./i18n.js";

const canvas = $("board-canvas");
const FLUSH_MS = 50, CURSOR_MS = 40, MAX_NUMBERS = 1000;  // the server accepts 1024 numbers (512 points) per stroke
const KINDS = { pen: PEN, line: LINE, rect: RECT, square: RECT, circle: CIRCLE };  // what each drawing tool makes (ADR 0068)
let drawing = null, flushing = null, lastCursor = 0, erasing = false, pending = null;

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
  if (!drawing || drawing.kind || drawing.points.length <= drawing.sent) return;  // only a pen stroke is watched live
  const { points, sent, color, width } = drawing;
  send("wb_pts", { points: points.slice(sent), color, width });
  drawing.sent = points.length;
}

function submit({ points, color, width, kind, text }) {  // a finished stroke, shape or text; if it cannot be sent, nobody sees it
  const fields = { points, color, width, ...(kind ? { kind } : {}), ...(text ? { words: text } : {}) };
  if (!send("wb_stroke", fields)) board.mine.pop();
}

function commit() {
  flush();
  const { points, kind } = drawing;
  if (kind && Math.hypot(points[2] - points[0], points[3] - points[1]) < 3) board.mine.pop();  // a shape that was only a click
  else submit(drawing);
  drawing = null;
}

function begin(x, y) {
  const kind = KINDS[board.tool];
  drawing = { points: kind ? [x, y, x, y] : [x, y], sent: 0, color: board.color, width: WIDTHS[board.width], kind };
  board.mine.push(drawing);
}

function reshape(x, y) {  // a shape follows the pointer with its far end; a square keeps its sides equal
  const [ox, oy] = drawing.points, dx = x - ox, dy = y - oy, side = Math.max(Math.abs(dx), Math.abs(dy));
  const square = board.tool === "square";
  drawing.points[2] = square ? ox + (dx < 0 ? -side : side) : x;
  drawing.points[3] = square ? oy + (dy < 0 ? -side : side) : y;
}

function extend(x, y) {
  if (drawing.kind) return reshape(x, y);
  const { points } = drawing, n = points.length;
  if (Math.hypot(x - points[n - 2], y - points[n - 1]) < 2) return;  // too close to matter
  points.push(x, y);
  flushing ||= setTimeout(flush, FLUSH_MS);
  if (points.length >= MAX_NUMBERS) { commit(); begin(x, y); }  // a very long line goes on as the next stroke
}

function placeText([x, y]) {  // the words are asked after the tap, where it was
  const text = prompt(t("board.textPrompt"))?.trim().slice(0, 200);
  if (!text) return;
  const stroke = { points: [x, y], color: board.color, width: WIDTHS[board.width], kind: TEXT, text };
  board.mine.push(stroke);
  submit(stroke);
  repaint();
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
  if (board.tool === "eraser") { erasing = true; erase(x, y); }
  else if (board.tool === "text") pending = [x, y];
  else begin(x, y);
  repaint();
});

canvas.addEventListener("pointermove", (event) => {
  if (panMove(event)) return;
  const [x, y] = at(event);
  shareMouse(x, y);
  if (erasing) erase(x, y);
  else if (drawing) { extend(x, y); repaint(); }
});

const finish = (event) => {
  if (panUp(event)) return;
  erasing = false;
  if (pending && event.type === "pointerup") placeText(pending);
  pending = null;
  if (drawing) { commit(); repaint(); }
};
canvas.addEventListener("pointerup", finish);
canvas.addEventListener("pointercancel", finish);

new ResizeObserver(([entry]) => { const { width, height } = entry.contentRect; if (width && height) fit(width, height); }).observe(canvas.closest(".board-area"));
