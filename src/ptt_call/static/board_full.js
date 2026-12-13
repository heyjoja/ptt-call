// Full screen for the whiteboard (ADR 0048): only the board, its tools and the call buttons stay on screen.
// It is a page layout, not the browser's Fullscreen API, so it also works on an iPhone.
import { $ } from "./state.js";
import { t } from "./i18n.js";

function setFull(on) {
  document.body.dataset.boardfull = on ? "on" : "off";
  const words = t(on ? "board.collapse" : "board.expand"), button = $("board-full");
  button.setAttribute("aria-pressed", String(on));
  button.setAttribute("aria-label", words);
  button.title = words;
}

export const isFull = () => document.body.dataset.boardfull === "on";
$("board-full").onclick = () => { setFull(!isFull()); $("board-full").blur(); };  // blur: Space stays push-to-talk
document.addEventListener("keydown", (event) => { if (event.key === "Escape" && isFull()) setFull(false); });
export const leaveFull = () => isFull() && setFull(false);  // the board was hidden: nothing to be full
