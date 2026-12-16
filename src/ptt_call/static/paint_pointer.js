// The pointer over the paint, eased (ADR 0092): where it is in 0..1 of the box (y up), how fast it moves and how present it is.
export const newPointer = () => ({ x: 0.5, y: 0.5, tx: 0.5, ty: 0.5, vx: 0, vy: 0, on: 0, onT: 0 });

export function aim(p, tx, ty, jump) {
  p.tx = tx; p.ty = ty; p.onT = 1;
  if (jump || p.on < 0.02) { p.x = tx; p.y = ty; }  // arrive where the pointer is, not from the middle
}

export const away = (p) => { p.onT = 0; };

export function ease(p, dt) {  // one step of the component's own easing
  const e = 1 - Math.exp(-dt * 7), x0 = p.x, y0 = p.y;
  p.x += (p.tx - p.x) * e;
  p.y += (p.ty - p.y) * e;
  p.vx += ((p.x - x0) / dt - p.vx) * e;
  p.vy += ((p.y - y0) / dt - p.vy) * e;
  p.on += (p.onT - p.on) * (1 - Math.exp(-dt * (p.onT > p.on ? 6 : 2.2)));
}
