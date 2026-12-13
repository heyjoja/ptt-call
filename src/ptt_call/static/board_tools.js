// The board's toolbar: pen, eraser, undo, colours and line widths (ADR 0044).
import { $, el, send } from "./state.js";
import { PALETTE, WIDTHS, board } from "./board_state.js";
import { onLanguage, t } from "./i18n.js";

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
    button.onclick = () => { board.color = i; board.tool = "pen"; choose("board-colors", i); setTool("pen"); };
    return button;
  }));
  $("board-widths").replaceChildren(...WIDTHS.map((px, i) => {
    const button = swatch(t(WIDTH_WORDS[i]), i === board.width, `--d: ${4 + i * 3}px`);
    button.classList.add("thick");
    button.onclick = () => { board.width = i; choose("board-widths", i); };
    return button;
  }));
}

function setTool(tool) {
  board.tool = tool;
  $("tool-pen").setAttribute("aria-pressed", String(tool === "pen"));
  $("tool-eraser").setAttribute("aria-pressed", String(tool === "eraser"));
}

$("tool-pen").onclick = () => setTool("pen");
$("tool-eraser").onclick = () => setTool("eraser");
$("tool-undo").onclick = () => send("wb_undo");
drawSwatches();
onLanguage(drawSwatches);
