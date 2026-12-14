// Dragging the row of cards sideways with the mouse (ADR 0081): an open hand over it, a closed one while it is dragged, with the main or
// the secondary button. A touch screen scrolls it with a swipe by itself, so only a mouse is handled here. A press that does not move is
// still a click on the card.
import { $ } from "./state.js";

const row = $("members"), STEP = 4;  // pixels before a press counts as a drag
let drag = null, swallow = false;

const scrollable = () => row.scrollWidth > row.clientWidth;
const refresh = () => row.classList.toggle("can-drag", scrollable());  // the open hand shows only when there is more to see

row.addEventListener("pointerdown", (event) => {
  swallow = false;  // a new press: the click of an earlier drag (if it ever came) is over
  if (event.pointerType !== "mouse" || ![0, 2].includes(event.button) || !scrollable()) return;
  drag = { x: event.clientX, left: row.scrollLeft, moving: false };
});

addEventListener("pointermove", (event) => {
  if (!drag) return;
  const moved = event.clientX - drag.x;
  if (!drag.moving && Math.abs(moved) < STEP) return;
  drag.moving = true;
  row.classList.add("dragging");  // the closed hand
  row.scrollLeft = drag.left - moved;
});

function release() {
  if (drag?.moving) swallow = true;  // the click that follows a drag is not a click on a card
  drag = null;
  row.classList.remove("dragging");
}
addEventListener("pointerup", release);
addEventListener("pointercancel", release);
row.addEventListener("click", (event) => { if (swallow) { event.stopPropagation(); event.preventDefault(); } swallow = false; }, true);
row.addEventListener("contextmenu", (event) => event.preventDefault());  // the secondary button drags: no menu opens

new ResizeObserver(refresh).observe(row);
new MutationObserver(refresh).observe(row, { childList: true });  // people come and go
refresh();
