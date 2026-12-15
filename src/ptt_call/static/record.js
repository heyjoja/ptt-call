// Recording the call (ADR 0084): a moderator's button next to the share button starts and stops it. While it records the
// dot blinks for everybody, so nobody is recorded without seeing it; only moderators can press it.
import { $, me, send, state } from "./state.js";
import { t } from "./i18n.js";
import { say } from "./snapshot.js";

const isMod = (m) => ["main", "moderator"].includes(m.roles?.[me()]);

let told = false, seen = null;  // this connection has been told about a recording that was already running when it arrived

function announce(m) {  // everybody is told in words, not only by the blinking dot
  if (m === seen) return;  // the same message drawn again (a language change) says nothing new
  seen = m;
  if (m.type === "recording") say(m.recording ? t(m.user === me() ? "record.startedMine" : "record.started", { name: m.user }) : t("record.stopped"));
  else if (m.recording && !told) say(t("record.on"));
  told = Boolean(m.recording);
}

export function renderRecord(m) {
  announce(m);
  const button = $("record"), on = Boolean(m.recording), mod = isMod(m);
  const words = t(!on ? "record.start" : mod ? "record.stop" : "record.on");
  button.hidden = !(on || (m.can_record && mod));  // without storage set up nobody sees it, unless a call is being recorded
  button.disabled = !mod;
  button.setAttribute("aria-pressed", String(on));
  button.setAttribute("aria-label", words);
  button.title = words;
  $("record-text").textContent = words;
}

$("record").onclick = () => { send("record", { on: !(state.last?.recording) }); $("record").blur(); };
