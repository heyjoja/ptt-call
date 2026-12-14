// Lines, rectangles, circles and texts on the whiteboard (ADR 0068): how they are painted, where they are and what the
// eraser touches. A shape is a stroke with a `kind`: its numbers are the two ends of a line, the two corners of a
// rectangle, the centre and one point of the edge of a circle, or the place of a text.
export const PEN = 0, LINE = 1, RECT = 2, CIRCLE = 3, TEXT = 4;
export const TEXT_SIZE = 6;  // a text is as tall in board units as its width setting times this
const measure = document.createElement("canvas").getContext("2d");

const sizeOf = ({ width }) => width * TEXT_SIZE;
export const fontOf = (stroke) => `600 ${sizeOf(stroke)}px Poppins, system-ui, sans-serif`;
const radius = ([cx, cy, x, y]) => Math.hypot(x - cx, y - cy);

export function textBox(stroke) {  // the box a text fills, from its top left corner
  measure.font = fontOf(stroke);
  return { x: stroke.points[0], y: stroke.points[1], w: measure.measureText(stroke.text).width, h: sizeOf(stroke) };
}

export function paintShape(c, stroke) {
  const p = stroke.points;
  if (stroke.kind === TEXT) { c.font = fontOf(stroke); c.textBaseline = "top"; return c.fillText(stroke.text, p[0], p[1]); }
  c.beginPath();
  if (stroke.kind === LINE) { c.moveTo(p[0], p[1]); c.lineTo(p[2], p[3]); }
  else if (stroke.kind === RECT) c.rect(p[0], p[1], p[2] - p[0], p[3] - p[1]);
  else c.arc(p[0], p[1], radius(p), 0, 2 * Math.PI);
  c.stroke();
}

export function boundsOf(stroke) {  // [left, top, right, bottom]
  const p = stroke.points;
  if (stroke.kind === TEXT) { const { x, y, w, h } = textBox(stroke); return [x, y, x + w, y + h]; }
  if (stroke.kind === CIRCLE) { const r = radius(p); return [p[0] - r, p[1] - r, p[0] + r, p[1] + r]; }
  const xs = p.filter((_, i) => i % 2 === 0), ys = p.filter((_, i) => i % 2);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}

export function inside(stroke, x, y) {  // is this point on the shape, its inside included? (to grab it)
  const p = stroke.points, margin = 8;
  if (stroke.kind === CIRCLE) return Math.hypot(x - p[0], y - p[1]) <= radius(p) + margin;
  const [left, top, right, bottom] = boundsOf(stroke);
  return x >= left - margin && x <= right + margin && y >= top - margin && y <= bottom + margin;
}
