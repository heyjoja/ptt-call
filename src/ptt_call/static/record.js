// Recording the call (ADR 0084): a moderator's button next to the share button starts and stops it. While it records the
// dot blinks for everybody, so nobody is recorded without seeing it; only moderators can press it.
import { $, me, send, state } from "./state.js";
import { t } from "./i18n.js";

const isMod = (m) => ["main", "moderator"].includes(m.roles?.[me()]);

export function renderRecord(m) {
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
