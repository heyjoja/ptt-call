// Entry point: each module wires its own handlers on import.
import "./i18n.js";
import "./preload.js";
import "./ui.js";
import "./tabs.js";
import "./bar.js";
import "./lang_menu.js";
import "./speaker.js";
import "./liveness.js";
import "./offline.js";
import "./meeting.js";
import "./ptt.js";
import "./board.js";
import "./tooltips.js";
import "./split.js";
import "./side_tabs.js";
import "./drag_scroll.js";
import { startTimer } from "./render.js";

startTimer();
