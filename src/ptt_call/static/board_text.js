// Writing a text right on the whiteboard (ADR 0083): a field opens where the tap was, in the chosen colour and size, Enter or a tap
// elsewhere puts the text on the board for everybody, Escape drops it. No browser pop-up.
import { t } from "./i18n.js";
import { PALETTE, W, WIDTHS, board, repaint, submitStroke, view } from "./board_state.js";
import { TEXT, TEXT_SIZE } from "./board_shapes.js";

let open = null;  // the field being written in: its element and its place on the board

function finish(keep) {
  if (!open) return;
  const { input, x, y } = open, text = input.value.trim().slice(0, 200);
  open = null;
  input.remove();
  if (!keep || !text) return;
  const stroke = { points: [x, y], color: board.color, width: WIDTHS[board.width], kind: TEXT, text };
  board.mine.push(stroke);
  submitStroke(stroke);
  repaint();
}

export function openTextBox(x, y, canvas) {
  finish(true);  // a field already open is finished first
  const box = canvas.getBoundingClientRect(), scale = (box.width * view.zoom) / W;  // screen pixels per board unit
  const input = Object.assign(document.createElement("input"), { type: "text", maxLength: 200, className: "board-text", placeholder: t("board.textHere") });
  input.setAttribute("aria-label", t("board.textHere"));
  Object.assign(input.style, { left: `${(x - view.x) * scale}px`, top: `${(y - view.y) * scale}px`, fontSize: `${WIDTHS[board.width] * TEXT_SIZE * scale}px`, color: PALETTE[board.color] });
  input.onkeydown = (event) => {
    if (event.isComposing) return;  // an accent or an input method is still being built
    if (event.key === "Enter") finish(true);
    else if (event.key === "Escape") finish(false);
  };
  input.onblur = () => finish(true);
  canvas.parentElement.append(input);
  input.focus();
  open = { input, x, y };
}
