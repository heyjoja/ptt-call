// Notices a connection that delivers nothing (ADR 0024) and measures how slow the working ones are (ADR 0031).
import { state, send } from "./state.js";
import { showQuality } from "./link_quality.js";
import { report } from "./signal.js";

let everyMs = 5000;  // heartbeat period; the server says what it wants (PTT_SIGNAL_EVERY) and judges silence in these units
const FIRST_WAIT_MS = 10000;  // before the first measurement the link is unknown: be generous
const MIN_WAIT_MS = 3000, MAX_WAIT_MS = 20000;
let srtt = null, lateAfter = 0, nextId = 1;
const sent = new Map();  // ping id -> when it left

export const setBeat = (seconds) => { if (seconds > 0) everyMs = Math.round(seconds * 1000); };

// A pong may take four round trips. A ping that already timed out doubles the wait, so a link that suddenly got
// slower is given enough time on the next try instead of being dropped over and over.
function patience() {
  const learned = srtt === null ? FIRST_WAIT_MS : 4 * srtt;
  return Math.min(MAX_WAIT_MS, Math.max(MIN_WAIT_MS, learned, 2 * lateAfter));
}

export function gotPong(id) {
  const leftAt = sent.get(id);
  if (leftAt === undefined) return;  // the answer to a ping from a socket we gave up on
  sent.delete(id);
  const sample = Date.now() - leftAt;
  srtt = srtt === null || sample > srtt ? sample : 0.7 * srtt + 0.3 * sample;  // worse is believed at once, better slowly
  lateAfter = 0;
  showQuality(srtt);
  report(srtt);  // one bit to the room, only if it changed
}

export function probe() {
  const ws = state.ws;
  if (!ws || ws.readyState !== 1) return;
  const id = nextId++, leftAt = Date.now(), wait = patience();
  sent.set(id, leftAt);
  send("ping", srtt === null ? { id } : { id, rtt: Math.round(srtt) });  // the server gives slow links more patience too
  setTimeout(() => {
    // Only this ping's own answer proves the round trip works: news from other people can still arrive over a link
    // whose messages from us go nowhere.
    const unanswered = sent.delete(id);
    if (state.ws === ws && unanswered) { lateAfter = wait; state.drop(); }
  }, wait);
}

(function beat() { setTimeout(() => { probe(); beat(); }, everyMs); })();
addEventListener("online", probe);
addEventListener("pageshow", probe);
document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && probe());
