// The wet paint behind the whole page (ADR 0092, 0097): a living mesh gradient, drawn with WebGL at 30 frames a second only
// while it is on screen, that twists around the pointer, in four fixed colours (paint_colors.js). There is one canvas for
// the page, fixed behind everything, so the roster redrawing never makes a context.
import { openGl } from "./paint_gl.js";
import { aim, away, ease, newPointer } from "./paint_pointer.js";
import { PALETTE } from "./paint_colors.js";

const FRAME_MS = 31, STILL = 9, MAX_DPR = 1.5;  // 30 frames a second, 1.5x pixel density at most, a pleasant still frame under reduced motion
const box = Object.assign(document.createElement("div"), { className: "wet-paint" });
const canvas = Object.assign(document.createElement("canvas"), { className: "wet-paint-canvas" });
box.setAttribute("aria-hidden", "true");
box.append(canvas);
const motion = matchMedia("(prefers-reduced-motion: reduce)"), pointer = newPointer();
const paint = { gl: null, refused: false, lost: false, raf: 0, last: 0, clock: STILL, seen: false };

const values = () => ({
  u_res: [canvas.width, canvas.height], u_t: paint.clock, u_ptr: [pointer.x, pointer.y, pointer.on], u_vel: [pointer.vx, pointer.vy],
  u_c0: PALETTE.rgb[0], u_c1: PALETTE.rgb[1], u_c2: PALETTE.rgb[2], u_c3: PALETTE.rgb[3], u_scale: 1,
});

function draw() {
  if (!paint.gl) return;
  paint.gl.draw(values());
  canvas.dataset.on = "1";
}

function size() {
  const d = Math.min(MAX_DPR, devicePixelRatio || 1);
  const w = Math.max(1, Math.round(box.clientWidth * d)), h = Math.max(1, Math.round(box.clientHeight * d));
  if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
  paint.gl?.size(w, h);
  if (!paint.raf) draw();
}

function frame(now) {
  paint.raf = requestAnimationFrame(frame);
  if (now - paint.last < FRAME_MS) return;
  const dt = Math.min(0.1, (now - paint.last) / 1000);
  paint.last = now;
  paint.clock += dt;
  ease(pointer, dt);
  draw();
}

function sync() {  // run only when it can be seen; with reduced motion draw on demand; if WebGL is refused the CSS gradient stays
  if (paint.seen && !paint.gl && !paint.refused && !paint.lost) {
    paint.gl = openGl(canvas);
    paint.refused = !paint.gl;
    size();
  }
  const go = paint.seen && !document.hidden && !motion.matches && Boolean(paint.gl);
  if (go && !paint.raf) { paint.last = performance.now() - 34; paint.raf = requestAnimationFrame(frame); }
  else if (!go && paint.raf) { cancelAnimationFrame(paint.raf); paint.raf = 0; }
  if (!paint.raf) draw();
}

function point(event) {  // the pointer anywhere over the panel: only inside the paint does it twist it
  const r = box.getBoundingClientRect(), x = (event.clientX - r.left) / (r.width || 1), y = 1 - (event.clientY - r.top) / (r.height || 1);
  if (x < 0 || x > 1 || y < 0 || y > 1) return leave();
  aim(pointer, x, y, !paint.raf);
  if (!paint.raf) { pointer.on = 1; draw(); }
}

function leave() {
  away(pointer);
  if (!paint.raf) { pointer.on = 0; draw(); }
}

function lose(event) {
  event.preventDefault();
  Object.assign(paint, { lost: true, gl: null });
  cancelAnimationFrame(paint.raf);
  paint.raf = 0;
  delete canvas.dataset.on;
}

const page = document.body;  // the paint is the background of the whole page; the pointer twists it anywhere
new ResizeObserver(size).observe(box);
new IntersectionObserver(([entry]) => { paint.seen = entry.isIntersecting; sync(); }).observe(box);
motion.addEventListener("change", sync);
document.addEventListener("visibilitychange", sync);
for (const name of ["pointermove", "pointerdown"]) page.addEventListener(name, point);
for (const name of ["pointerleave", "pointercancel"]) page.addEventListener(name, leave);
page.addEventListener("pointerup", (event) => event.pointerType === "touch" && leave());
canvas.addEventListener("webglcontextlost", lose);
canvas.addEventListener("webglcontextrestored", () => { paint.lost = false; sync(); });

const still = (c) => `radial-gradient(60% 70% at 14% 22%, ${c[0]}, transparent 70%), radial-gradient(50% 60% at 86% 20%, ${c[2]}, transparent 72%), radial-gradient(55% 60% at 70% 92%, ${c[3]}, transparent 70%), ${c[1]}`;

page.prepend(box);  // behind everything on the page
box.style.setProperty("--wp-still", still(PALETTE.css));
