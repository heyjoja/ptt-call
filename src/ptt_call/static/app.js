// Entry point: each module wires its own handlers on import.
import "./ui.js";
import "./meeting.js";
import "./ptt.js";
import { startTimer } from "./render.js";

startTimer();
