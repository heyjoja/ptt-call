// The other people's mice on the board: a small arrow in their colour with their name (ADR 0044).
import { $, el } from "./state.js";
import { hue } from "./ui.js";
import { W, onPan, view } from "./board_state.js";

const IDLE_MS = 4000;  // a mouse that has not moved for this long is taken off the board
const nodes = new Map(), where = new Map();  // where: user -> last [x, y] in board units
const ARROW = "M3 2l7 18 2.6-7.4L20 10z";

function make(user) {
  const node = el("div", "", { className: "cursor" });
  node.dataset.user = user;
  node.style.setProperty("--hue", hue(user));
  node.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ARROW}"/></svg>`;
  node.append(el("span", user));
  $("cursors").append(node);
  nodes.set(user, node);
  return node;
}

export function dropCursor(user) {
  nodes.get(user)?.remove();
  nodes.delete(user);
  where.delete(user);
}

function place(user) {
  const [x, y] = where.get(user), node = nodes.get(user);
  node.style.left = `${(((x - view.x) * view.zoom) / W) * 100}%`;
  node.style.top = `${(((y - view.y) * view.zoom) / view.h) * 100}%`;
}

onPan(() => nodes.forEach((_, user) => place(user)));  // the board moved under the mice

export function moveCursor(user, x, y) {
  const node = nodes.get(user) || make(user);
  where.set(user, [x, y]);
  place(user);
  clearTimeout(node.idle);
  node.idle = setTimeout(() => dropCursor(user), IDLE_MS);
}

export const dropAllCursors = () => [...nodes.keys()].forEach(dropCursor);
