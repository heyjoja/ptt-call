// Export everything drawn as one PNG (ADR 0068): the box around all the strokes, on white, downloaded by the page itself.
import { $ } from "./state.js";
import { board, paintStroke } from "./board_state.js";
import { boundsOf } from "./board_shapes.js";
import { t } from "./i18n.js";

const MARGIN = 40, MIN_SIDE = 200, MAX_SIDE = 4000;  // the picture is never bigger than this on either side

function box(strokes) {
  const all = strokes.map(boundsOf);
  const left = Math.min(...all.map((b) => b[0])) - MARGIN, top = Math.min(...all.map((b) => b[1])) - MARGIN;
  const right = Math.max(...all.map((b) => b[2])) + MARGIN, bottom = Math.max(...all.map((b) => b[3])) + MARGIN;
  return { left, top, w: Math.max(MIN_SIDE, right - left), h: Math.max(MIN_SIDE, bottom - top) };
}

function picture(strokes) {
  const { left, top, w, h } = box(strokes), scale = Math.min(2, MAX_SIDE / Math.max(w, h));
  const canvas = Object.assign(document.createElement("canvas"), { width: Math.ceil(w * scale), height: Math.ceil(h * scale) });
  const c = canvas.getContext("2d");
  c.fillStyle = "#fff";
  c.fillRect(0, 0, canvas.width, canvas.height);
  c.setTransform(scale, 0, 0, scale, -left * scale, -top * scale);
  strokes.forEach((stroke) => paintStroke(c, stroke));
  return canvas;
}

function download(blob) {
  const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: `${t("board.file")}-${new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-")}.png` });
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export function exportBoard() {
  const strokes = [...board.strokes.values()];
  if (!strokes.length) { $("status").textContent = t("board.empty"); return; }
  picture(strokes).toBlob((blob) => blob && download(blob), "image/png");
}
