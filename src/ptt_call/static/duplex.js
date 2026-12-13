// Open-microphone mode (ADR 0028): no floor; each person opens and closes their own microphone and everyone may talk at once.
import { $, send, spaceHint, state } from "./state.js";
import { t } from "./i18n.js";
import { syncMic, micReady, micFailed } from "./audio.js";

const WORDS = {  // the same list and button, with a smaller meaning while the microphones are open
  open: { title: "queue.hands.title", hint: "queue.hands.hint" },
  floor: { title: "queue.floor.title", hint: "queue.floor.hint" },
};

export const handLabel = (open, waiting) => t(open ? (waiting ? "hand.lower" : "hand.raise") : waiting ? "hand.leave" : "hand.request");

export const isOpen = () => state.last?.duplex === true;

export function toggleMic() {
  state.micOpen = micFailed() ? true : !state.micOpen;  // after a failure a tap tries again
  syncMic(state.micOpen);
  state.refresh();
}

export function duplexLabel() {  // [words, is it an instruction the person no longer needs once they have learned, description]
  if (!state.micOpen) return [t("talk.talk") + spaceHint("press"), true];
  if (micFailed()) return [t("talk.micProblemTap"), false];
  return micReady() ? [t("talk.talking"), true] : [t("talk.waiting"), false, t("talk.waitingMic")];
}

export function renderDuplex(m) {
  if (!m.duplex) state.micOpen = false;  // back to one speaker at a time: every microphone closes
  else if (state.pressed) { clearTimeout(state.tail); state.tail = state.pressed = null; }  // a turn held while it opened is over
  const words = WORDS[m.duplex ? "open" : "floor"];
  $("queue-title").textContent = $("queue-tab").textContent = t(words.title);
  $("queue-hint").textContent = t(words.hint);
  $("duplex-switch").checked = m.duplex;
  document.body.dataset.duplex = String(m.duplex);
}

const CONFIRM_MS = 2000;  // how long the server has to confirm the new mode

$("duplex-switch").onchange = (e) => {
  const box = e.target, wanted = box.checked;
  send("duplex", { on: wanted });
  box.blur();
  setTimeout(() => {  // the switch only means what the server says: an unconfirmed change is undone
    if (box.checked !== wanted || isOpen() === wanted) return;  // confirmed, or flipped again meanwhile
    box.checked = isOpen();
    $("status").textContent = t("status.duplexUnconfirmed");
  }, CONFIRM_MS);
};
