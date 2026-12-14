// What the server tells us about the board (ADR 0044): strokes, erasures, live pieces and mice.
import { $, me } from "./state.js";
import { board, addStroke, rebuild, repaint } from "./board_state.js";
import { moveCursor } from "./cursors.js";
import { t } from "./i18n.js";
import { holding } from "./board_move.js";

const toStroke = ([id, user, color, width, points, kind, text]) => ({ id, user, color, width, points, kind, text });

function onStroke(stroke) {
  addStroke(stroke);
  board.live.delete(stroke.user);  // their finished stroke replaces the live pieces
  if (stroke.user === me()) board.mine.shift();  // the server's copy replaces my own
  repaint();
}

function onPieces({ user, points, color, width }) {
  const live = board.live.get(user) || { points: [], color, width };
  live.points.push(...points);
  board.live.set(user, live);
  repaint();
}

const HANDLERS = {
  wb_state: (m) => { board.strokes = new Map(m.strokes.map(toStroke).map((s) => [s.id, s])); rebuild(); },
  wb_stroke: (m) => onStroke(toStroke(m.stroke)),
  wb_erase: (m) => { board.strokes.delete(m.id); board.erasing.delete(m.id); rebuild(); },
  wb_move: (m) => { const stroke = board.strokes.get(m.id); if (stroke && holding() !== m.id) { stroke.points = m.points; rebuild(); } },  // somebody slid a shape or a text; not the one in my hand
  wb_pts: onPieces,
  cursor: (m) => moveCursor(m.user, m.x, m.y),
  wb_full: () => { board.mine.shift(); repaint(); $("status").textContent = t("board.full"); },
};

export const isBoardMessage = (m) => m.type in HANDLERS;
export const handleBoard = (m) => HANDLERS[m.type](m);
