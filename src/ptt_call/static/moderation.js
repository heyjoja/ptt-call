// Moderator controls. The server re-checks every action (ADR 0010); hiding buttons is only UX.
import { $, me, send, actionButton } from "./state.js";

const isMod = (m) => ["main", "moderator"].includes(m.roles[me()]);
const isMain = (m) => m.roles[me()] === "main";

export function memberActions(m, user) {
  const buttons = [];
  if (isMod(m) && user !== m.holder && user !== m.pending) buttons.push(actionButton("Give floor", { action: "give", target: user }));
  if (isMain(m) && !m.roles[user]) buttons.push(actionButton("Make moderator", { action: "appoint", target: user }));
  if (isMain(m) && m.roles[user] === "moderator") buttons.push(actionButton("Remove moderator", { action: "revoke", target: user }));
  return buttons;
}

export function queueActions(m, user, position) {
  if (!isMod(m)) return [];
  const up = actionButton("▲", { action: "move", target: user, index: position - 1 }, `Move ${user} up`);
  const down = actionButton("▼", { action: "move", target: user, index: position + 1 }, `Move ${user} down`);
  up.disabled = position === 0;
  down.disabled = position === m.queue.length - 1;
  return [up, down, actionButton("✕", { action: "remove", target: user }, `Remove ${user} from the queue`)];
}

export function renderModeration(m) {
  $("mod-panel").hidden = !isMod(m);
  $("end-meeting").hidden = !isMain(m);  // only the main moderator can end it (ADR 0014)
  $("mod-panel").querySelector('[data-action="cut"]').disabled = !m.holder && !m.pending;
  for (const [id, key] of [["turn-limit", "turn"], ["claim-limit", "claim"]]) {
    if (document.activeElement !== $(id)) $(id).value = m.limits[key];  // do not clobber typing
  }
}

function onAction(event) {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const { action, target, index } = button.dataset;
  if (action === "end" && !confirm("End the meeting for everyone?")) return;
  send(action, { target, index: index === undefined ? undefined : Number(index) });
  button.blur();  // keep Space for push-to-talk
}

function onLimits(event) {
  event.preventDefault();
  send("limits", { turn: Number($("turn-limit").value), claim: Number($("claim-limit").value) });
}

document.addEventListener("click", onAction);
$("limits").onsubmit = onLimits;
