// The line between the shared screen and the whiteboard, or the poll, when both are open (ADR 0072, 0073). Invisible until the pointer is on it,
// then three dots and a hand; drag it to give either side more room. The keyboard moves it with the arrow keys.
import { $ } from "./state.js";

const stage = document.querySelector(".stage"), grip = $("split-grip");
const MIN = 20, MAX = 80, STEP = 2;  // percent of the stage each side may take
let split = 50, drag = null;

function place(value) {
  split = Math.round(Math.min(MAX, Math.max(MIN, value)));
  stage.style.setProperty("--split", String(split));
  grip.setAttribute("aria-valuenow", String(split));
}

grip.addEventListener("pointerdown", (event) => {
  if (event.button > 0) return;
  grip.setPointerCapture(event.pointerId);
  drag = true;
  document.body.dataset.dragging = "split";  // the hand stays a hand while the pointer goes off the line
});

grip.addEventListener("pointermove", (event) => {
  if (!drag) return;
  const left = (document.body.dataset.poll === "on" ? $("poll-view") : document.querySelector(".board")).getBoundingClientRect().left;
  const right = $("screen-view").getBoundingClientRect().right;  // the two sides together, whatever is on the left
  place(((event.clientX - left) / (right - left)) * 100);
});

const release = () => { drag = null; delete document.body.dataset.dragging; };
grip.addEventListener("pointerup", release);
grip.addEventListener("pointercancel", release);

grip.addEventListener("keydown", (event) => {
  if (event.key === "ArrowLeft") { place(split - STEP); event.preventDefault(); }
  if (event.key === "ArrowRight") { place(split + STEP); event.preventDefault(); }
});
