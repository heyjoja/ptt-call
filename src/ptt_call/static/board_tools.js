// The board's toolbar: pen, shapes, text, eraser, undo, export, colours and line widths (ADR 0044, 0068).
import { $, el, send } from "./state.js";
import { PALETTE, WIDTHS, board } from "./board_state.js";
import { onLanguage, t } from "./i18n.js";
import { exportBoard } from "./board_export.js";

const WIDTH_WORDS = ["board.thin", "board.medium", "board.thick"];

function choose(group, index) {
  [...$(group).children].forEach((button, i) => button.setAttribute("aria-pressed", String(i === index)));
}

function swatch(label, pressed, style) {
  const button = el("button", "", { type: "button", className: "swatch", title: label });
  button.setAttribute("aria-label", label);
  button.setAttribute("aria-pressed", String(pressed));
  button.style.cssText = style;
  return button;
}

function drawSwatches() {
  $("board-colors").replaceChildren(...PALETTE.map((hex, i) => {
    const button = swatch(t("board.color", { n: i + 1 }), i === board.color, `--c: ${hex}`);
    button.onclick = () => { board.color = i; choose("board-colors", i); if (board.tool === "eraser") setTool("pen"); };  // a colour is for drawing, whatever is being drawn
    return button;
  }));
  $("board-widths").replaceChildren(...WIDTHS.map((px, i) => {
    const button = swatch(t(WIDTH_WORDS[i]), i === board.width, `--d: ${4 + i * 3}px`);
    button.classList.add("thick");
    button.onclick = () => { board.width = i; choose("board-widths", i); };
    return button;
  }));
}

const TOOLS = ["pen", "line", "rect", "square", "circle", "text", "move", "eraser"];

function setTool(tool) {
  board.tool = tool;
  $("board-canvas").style.cursor = "";  // the canvas cursor follows the tool again
  TOOLS.forEach((name) => $(`tool-${name}`).setAttribute("aria-pressed", String(name === tool)));
}

TOOLS.forEach((name) => { $(`tool-${name}`).onclick = () => setTool(name); });
$("tool-undo").onclick = () => send("wb_undo");
$("tool-export").onclick = exportBoard;
drawSwatches();
onLanguage(drawSwatches);
