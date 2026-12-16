// The whiteboard is opt-in (ADR 0047): a moderator's button shows it for everybody. Until then the page is the
// classic one (big stage, tiles in the middle). When it is on, the people move to the right panel as circles.
import { $, me, send, state } from "./state.js";
import { t } from "./i18n.js";
import { setTab } from "./tabs.js";
import { repaint } from "./board_state.js";
import { leaveFull } from "./board_full.js";

const isMod = (m) => ["main", "moderator"].includes(m.roles[me()]);

/* The people go to the right panel as circles while the whiteboard is on, and also while a screen is shared (ADR 0107). */
export const aside = (m) => Boolean(m.board) || document.body.dataset.screen === "on";

export function renderBoardMode(m) {
  const on = Boolean(m.board), roster = document.querySelector(".roster"), people = aside(m);
  const mode = on ? "on" : "off";
  if (document.body.dataset.people !== (people ? "aside" : "stage")) {
    document.body.dataset.people = people ? "aside" : "stage";
    if (people) $("person").before(roster);
    else document.querySelector(".stage").after(roster);
  }
  if (document.body.dataset.board !== mode) {
    document.body.dataset.board = mode;
    if (on) { setTab("board"); requestAnimationFrame(repaint); }  // a phone opens on the board, also for somebody who joins late
    else { leaveFull(); if (document.body.dataset.tab === "board") setTab("meeting"); }
  }
  const toggle = $("board-toggle"), words = t(on ? "board.close" : "board.open");
  toggle.hidden = !isMod(m);
  toggle.setAttribute("aria-pressed", String(on));
  toggle.setAttribute("aria-label", words);
  toggle.title = words;
}

$("board-toggle").onclick = () => { send("board", { on: !(state.last?.board) }); $("board-toggle").blur(); };
