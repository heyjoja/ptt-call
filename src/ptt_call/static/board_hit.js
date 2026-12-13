// Which strokes the eraser touches. A scan of every stroke per move is fine for the boards we allow (shortcut:
// no spatial index, add one if boards of thousands of strokes feel slow).
const RADIUS = 18;

function near(x, y, [ax, ay, bx, by], r) {  // is (x, y) within r of the segment a-b?
  const dx = bx - ax, dy = by - ay, len = dx * dx + dy * dy;
  const k = len ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / len)) : 0;
  return Math.hypot(x - (ax + k * dx), y - (ay + k * dy)) <= r;
}

export function touches({ points: p, width }, x, y, zoom) {
  const r = RADIUS / zoom + width / 2;  // the eraser is the same size on screen at any zoom
  if (p.length === 2) return near(x, y, [p[0], p[1], p[0], p[1]], r);
  for (let i = 0; i + 3 < p.length; i += 2) if (near(x, y, p.slice(i, i + 4), r)) return true;
  return false;
}
