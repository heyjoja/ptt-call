// The whiteboard's shared state and how it is painted (ADR 0044). The board is 1600 wide and as tall as the window allows: the
// page scales it, so every window agrees on where things are. Committed strokes live on a hidden canvas
// (`cache`) so a mouse move only has to blit it and paint the few strokes still being drawn.
import { $, send } from "./state.js";
import { paintShape } from "./board_shapes.js";

export const W = 1600;  // the width is shared; the height each screen shows follows its window (600 to 3600)
export const LIMIT = 100000;  // the same limit as the server: the plane is endless in practice
export const view = { h: 900, x: 0, y: 0, zoom: 1 };  // what this screen shows: its top-left corner in board units, the screen height in pixels-of-board and the zoom
const MIN_ZOOM = 0.1, MAX_ZOOM = 6;
const pose = (c) => c.setTransform(view.zoom, 0, 0, view.zoom, -view.x * view.zoom, -view.y * view.zoom);  // board units -> screen
const panned = [];
export const onPan = (listener) => { panned.push(listener); };
export const PALETTE = ["#14171f", "#e0484f", "#f5a623", "#26a269", "#2f66e8", "#8e44ad", "#00a6c8", "#8a6d3b"];  // a colour travels as its index
export const WIDTHS = [3, 6, 14];
export const board = {
  strokes: new Map(),  // id -> {id, user, color, width, points, kind, text}, as the server keeps them
  live: new Map(),  // user -> a stroke somebody else is drawing right now
  mine: [],  // my strokes not yet confirmed by the server: the first ones sent, the last one maybe still in my hand
  erasing: new Set(),  // ids already asked to be erased, so a drag does not ask twice
  tool: "pen", color: 0, width: 1,  // the tool: pen, line, rect, square, circle, text or eraser
};

const canvas = $("board-canvas"), ctx = canvas.getContext("2d");
const cache = Object.assign(document.createElement("canvas"), { width: W, height: view.h }), cacheCtx = cache.getContext("2d");

export function paintStroke(c, stroke) {
  const { points: p, color, width } = stroke;
  c.strokeStyle = c.fillStyle = PALETTE[color] ?? PALETTE[0];
  c.lineWidth = width;
  c.lineCap = c.lineJoin = "round";
  if (stroke.kind) return paintShape(c, stroke);  // a line, rectangle, circle or text
  c.beginPath();
  if (p.length === 2) { c.arc(p[0], p[1], width / 2, 0, 2 * Math.PI); return c.fill(); }  // a tap is a dot
  c.moveTo(p[0], p[1]);
  for (let i = 2; i < p.length; i += 2) c.lineTo(p[i], p[i + 1]);
  c.stroke();
}

export function repaint() {
  ctx.clearRect(0, 0, W, view.h);
  ctx.drawImage(cache, 0, 0);
  ctx.save();
  pose(ctx);
  [...board.live.values(), ...board.mine].forEach((stroke) => paintStroke(ctx, stroke));
  ctx.restore();
}

export function rebuild() {  // after an erase or a whole new board: paint every committed stroke again
  cacheCtx.clearRect(0, 0, W, view.h);
  cacheCtx.save();
  pose(cacheCtx);
  board.strokes.forEach((stroke) => paintStroke(cacheCtx, stroke));
  cacheCtx.restore();
  repaint();
}

export function addStroke(stroke) {
  board.strokes.set(stroke.id, stroke);
  cacheCtx.save();
  pose(cacheCtx);
  paintStroke(cacheCtx, stroke);
  cacheCtx.restore();
}

export function resetBoard() {  // a new connection: the server sends the board again (nothing, if it is empty)
  board.strokes.clear(); board.live.clear(); board.erasing.clear(); board.mine.length = 0;
  rebuild();
}

export function fit(areaW, areaH) {  // the board fills the whole area: its height follows the area's shape
  const h = Math.max(600, Math.min(3600, Math.round((W * areaH) / areaW)));
  if (h === view.h) return;
  view.h = canvas.height = cache.height = h;
  canvas.parentElement.style.setProperty("--ar", W / h);
  rebuild();
  panned.forEach((listener) => listener());
}

let queued = false;
const between = (v, low, high) => Math.max(low, Math.min(high, v));
export function moveView(x, y, zoom = view.zoom) {  // many moves in one frame cost one redraw
  view.zoom = between(zoom, MIN_ZOOM, MAX_ZOOM);
  view.x = between(x, -LIMIT, LIMIT - W / view.zoom);
  view.y = between(y, -LIMIT, LIMIT - view.h / view.zoom);
  if (queued) return;
  queued = true;
  requestAnimationFrame(() => { queued = false; rebuild(); panned.forEach((listener) => listener()); });
}

export function zoomAt(factor, fx, fy) {  // the point (fx, fy), as a fraction of the screen, stays where it is
  const bx = view.x + (fx * W) / view.zoom, by = view.y + (fy * view.h) / view.zoom;
  const zoom = between(view.zoom * factor, MIN_ZOOM, MAX_ZOOM);
  moveView(bx - (fx * W) / zoom, by - (fy * view.h) / zoom, zoom);
}

export function submitStroke({ points, color, width, kind, text }) {  // a finished stroke, shape or text; if it cannot be sent, nobody sees it
  const fields = { points, color, width, ...(kind ? { kind } : {}), ...(text ? { words: text } : {}) };
  if (!send("wb_stroke", fields)) board.mine.pop();
}
