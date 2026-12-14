// Shared page state and tiny DOM helpers.
import { t } from "./i18n.js";
export const $ = (id) => document.getElementById(id);
export const state = {
  ws: null, deadline: null, pressed: false, mine: { holder: false, pending: false, queued: false },
  touched: false,  // has pressed the talk button in this page
  learned: (() => { try { return localStorage.getItem("ptt-learned") === "1"; } catch { return false; } })(),  // has pressed the talk button before
  micAllowed: false,  // the browser has the microphone permission (ADR 0034)
  speaking: new Set(),  // names whose audio is arriving (or leaving) right now, measured on this device (ADR 0037)
  voice: false,  // the person is talking right now, as heard on this device
  signals: {},  // user -> 0 bad, 1 medium, 2 good, as the server last told us (ADR 0032)
  waitingSince: null,  // when the last press left, until the server answers (ADR 0031)
  micOpen: false,  // open-microphone mode: my microphone is on (ADR 0028)
  tail: null,  // timer of the release tail (ADR 0019); null when not releasing
  last: null,  // last snapshot drawn
  sharing: new Set(),  // names whose screen is shared right now (ADR 0069), so a moderator can be offered a stop button
  drop: () => {},  // gives up on a silent connection and reconnects; connection.js sets it
  refresh: () => {},  // redraws the talk button; render.js sets it
};
const SPACE = { hold: "hint.space.hold", press: "hint.space.press" };
export const spaceHint = (verb) => (matchMedia("(pointer: coarse)").matches ? "" : t(SPACE[verb]));  // no keyboard on a phone
export const me = () => $("user").value;
export const who = (u) => (u === me() ? t("you") : u);

export function send(type, extra = {}) {
  if (!state.ws || state.ws.readyState !== 1) return false;  // the caller decides whether a lost message matters
  state.ws.send(JSON.stringify({ type, ...extra }));
  return true;
}

export const el = (tag, text = "", props = {}) => Object.assign(document.createElement(tag), { textContent: text }, props);

export function actionButton(label, data, title = "") {
  const button = el("button", label, { type: "button", title });
  Object.assign(button.dataset, data);
  return button;
}
