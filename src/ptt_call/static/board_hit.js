// Which strokes the eraser touches. A scan of every stroke per move is fine for the boards we allow (shortcut:
// no spatial index, add one if boards of thousands of strokes feel slow).
import { CIRCLE, LINE, RECT, TEXT, textBox } from "./board_shapes.js";
const RADIUS = 18;

function near(x, y, [ax, ay, bx, by], r) {  // is (x, y) within r of the segment a-b?
  const dx = bx - ax, dy = by - ay, len = dx * dx + dy * dy;
  const k = len ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / len)) : 0;
  return Math.hypot(x - (ax + k * dx), y - (ay + k * dy)) <= r;
}

function edges([ax, ay, bx, by]) {  // the four sides of a rectangle
  return [[ax, ay, bx, ay], [bx, ay, bx, by], [bx, by, ax, by], [ax, by, ax, ay]];
}

function touchesShape(stroke, x, y, r) {
  const p = stroke.points;
  if (stroke.kind === LINE) return near(x, y, p, r);
  if (stroke.kind === RECT) return edges(p).some((side) => near(x, y, side, r));
  if (stroke.kind === CIRCLE) return Math.abs(Math.hypot(x - p[0], y - p[1]) - Math.hypot(p[2] - p[0], p[3] - p[1])) <= r;
  const box = textBox(stroke);  // TEXT: anywhere in the box it fills
  return x >= box.x - r && x <= box.x + box.w + r && y >= box.y - r && y <= box.y + box.h + r;
}

export function touches(stroke, x, y, zoom) {
  const { points: p, width } = stroke, r = RADIUS / zoom + (stroke.kind === TEXT ? 0 : width / 2);  // the eraser is the same size on screen at any zoom
  if (stroke.kind) return touchesShape(stroke, x, y, r);
  if (p.length === 2) return near(x, y, [p[0], p[1], p[0], p[1]], r);
  for (let i = 0; i + 3 < p.length; i += 2) if (near(x, y, p.slice(i, i + 4), r)) return true;
  return false;
}
