// The whiteboard is opt-in (ADR 0047): a moderator's button shows it for everybody. Until then the page is the
// classic one (big stage, tiles in the middle). When it is on, the people move to the right panel as circles.
import { $, me, send, state } from "./state.js";
import { t } from "./i18n.js";
import { setTab } from "./tabs.js";
import { repaint } from "./board_state.js";
import { leaveFull } from "./board_full.js";

const isMod = (m) => ["main", "moderator"].includes(m.roles[me()]);

export function renderBoardMode(m) {
  const on = Boolean(m.board), roster = document.querySelector(".roster");
  const mode = on ? "on" : "off";
  if (document.body.dataset.board !== mode) {
    document.body.dataset.board = mode;
    if (on) { $("person").before(roster); setTab("board"); }  // people into the right panel; a phone opens on the board, also for somebody who joins late
    else { leaveFull(); document.querySelector(".stage").after(roster); if (document.body.dataset.tab === "board") setTab("meeting"); }
    if (on) requestAnimationFrame(repaint);
  }
  const toggle = $("board-toggle"), words = t(on ? "board.close" : "board.open");
  toggle.hidden = !isMod(m);
  toggle.setAttribute("aria-pressed", String(on));
  toggle.setAttribute("aria-label", words);
  toggle.title = words;
}

$("board-toggle").onclick = () => { send("board", { on: !(state.last?.board) }); $("board-toggle").blur(); };
