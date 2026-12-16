// Moderator controls. The server re-checks every action (ADR 0010); hiding buttons is only UX.
import { $, me, send, state, actionButton } from "./state.js";
import { t } from "./i18n.js";

const isMod = (m) => ["main", "moderator"].includes(m.roles[me()]);
const isMain = (m) => m.roles[me()] === "main";

export function memberActions(m, user) {
  const buttons = [];
  if (m.guests?.includes(user) || m.reserved?.includes(user)) return buttons;  // a voice agent is not a person: no floor, no moderator role (ADR 0052)
  if (user === me()) return buttons;  // nobody gives themselves the floor or a role from their own card (ADR 0115)
  if (isMod(m) && !m.duplex && user !== m.holder && user !== m.pending) buttons.push(actionButton(t("act.give"), { action: "give", target: user }, t("tip.give", { name: user })));
  if (isMain(m) && !m.roles[user]) buttons.push(actionButton(t("act.appoint"), { action: "appoint", target: user }, t("tip.appoint", { name: user })));
  if (isMain(m) && m.roles[user] === "moderator") buttons.push(actionButton(t("act.revoke"), { action: "revoke", target: user }, t("tip.revoke", { name: user })));
  if (isMod(m) && user !== me() && state.sharing.has(user)) buttons.push(actionButton(t("act.stopScreen"), { action: "stop_screen", target: user }, t("tip.stopScreen", { name: user })));  // their screen is up: a moderator can end it (ADR 0070)
  return buttons;
}

export function queueActions(m, user, position) {
  if (!isMod(m)) return [];
  const up = actionButton("▲", { action: "move", target: user, index: position - 1 }, t("act.up", { name: user }));
  const down = actionButton("▼", { action: "move", target: user, index: position + 1 }, t("act.down", { name: user }));
  up.disabled = position === 0;
  down.disabled = position === m.queue.length - 1;
  return [up, down, actionButton("✕", { action: "remove", target: user }, t("act.remove", { name: user }))];
}

export function renderModeration(m) {
  $("mod-panel").hidden = !isMod(m);
  $("end-meeting").hidden = !isMain(m);  // only the main moderator can end it (ADR 0014)
  $("mod-panel").querySelector('[data-action="cut"]').disabled = !m.holder && !m.pending;
}

function onAction(event) {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const { action, target, index } = button.dataset;
  if (action === "end" && !confirm(t("confirm.end"))) return;
  send(action, { target, index: index === undefined ? undefined : Number(index) });
  button.blur();  // keep Space for push-to-talk
}

document.addEventListener("click", onAction);
