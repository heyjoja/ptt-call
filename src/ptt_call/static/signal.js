// This device's own verdict on its signal, sent to the room as a single bit, and the icon everyone sees (ADR 0032).
import { send, state } from "./state.js";
import { onLanguage, t } from "./i18n.js";

// Two thresholds, so the verdict changes only when the link really got worse or better, not around one value.
const WORSE_THAN_MS = 1200;
const BETTER_THAN_MS = 800;
let bit = 1, reportedOn = null, reportedBit = null;
const WORDS = { 2: "signal.good", 1: "signal.medium", 0: "signal.bad" };

export function verdict(roundTrip) {
  if (roundTrip > WORSE_THAN_MS) bit = 0;
  else if (roundTrip < BETTER_THAN_MS) bit = 1;
  return bit;
}

// Said once per connection and then only when it changes: the heartbeat already tells the server we are alive.
export function report(roundTrip) {
  const q = verdict(roundTrip);
  if (reportedOn === state.ws && reportedBit === q) return;
  if (send("sig", { q })) { reportedOn = state.ws; reportedBit = q; }
}

function setLevel(icon, level) {
  icon.dataset.level = level ?? "unknown";
  const text = t("signal.label", { word: t(WORDS[level] ?? "signal.unknown") });
  icon.title = text;
  icon.setAttribute("aria-label", text);
}

export function signalIcon(user) {
  const icon = document.createElement("span");
  icon.className = "signal";
  icon.dataset.user = user;
  icon.setAttribute("role", "img");
  icon.append(...[1, 2, 3].map(() => document.createElement("i")));
  setLevel(icon, state.signals[user]);
  return icon;
}

export function applyLevels(levels) {
  Object.assign(state.signals, levels);
  document.querySelectorAll(".signal").forEach((icon) => setLevel(icon, state.signals[icon.dataset.user]));
}

export function forgetSignals() {  // our own link just dropped: what we knew about the others is stale
  state.signals = {};
  applyLevels({});
}

onLanguage(() => applyLevels({}));
