// Calling Aimee by typing (ADR 0058): for moderators in any browser, Firefox included, where voice recognition is missing.
// It sends the same message as speaking does; here no name is needed, because typing it is deliberate.
import { $, me, send, state } from "./state.js";

const isModerator = (m) => ["main", "moderator"].includes(m.roles[me()]);

export function renderAimeeAsk(m) {
  const can = Boolean(m.reserved?.length) && isModerator(m);  // a meeting with a voice agent, and a moderator
  $("aimee-ask").hidden = !can;
  if (!can) $("aimee-form").hidden = true;
}

export function closeAimeeAsk() {  // leaving the meeting: nothing of it stays open
  $("aimee-form").hidden = true;
  $("aimee-ask").setAttribute("aria-expanded", "false");
}

function toggle(open) {
  $("aimee-form").hidden = !open;
  $("aimee-ask").setAttribute("aria-expanded", String(open));
  if (open) $("aimee-text").focus();
}

$("aimee-ask").onclick = () => toggle($("aimee-form").hidden);
$("aimee-stop").onclick = () => send("aimee_stop");
$("aimee-form").onsubmit = (event) => {
  event.preventDefault();
  const text = $("aimee-text").value.trim();
  if (text && send("aimee", { text })) { $("aimee-text").value = ""; toggle(false); }
};
$("aimee-text").onkeydown = (event) => { if (event.key === "Escape") toggle(false); };
