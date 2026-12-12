// The WebSocket to the meeting: connecting, and coming back by itself after a drop (ADR 0017).
import { $, state } from "./state.js";
import { render } from "./render.js";
import { setChip, showNotice, showView } from "./ui.js";
import { playJoin } from "./sound.js";
import { connectAudio, disconnectAudio } from "./audio.js";
import { creatorToken, loadSession, saveSession, clearSession, showInUrl } from "./session.js";

// Close codes where trying again makes no sense.
const FATAL = new Set([1008, 4400, 4403, 4404, 4409, 4410, 4411]);
const CLOSED = {
  4400: "invalid name: use letters, numbers, spaces and . _ ' - (up to 32 characters)",
  4404: "meeting not found",
  4403: "invalid creator token",
  4409: "name already taken",
  4410: "the meeting was ended",
  4411: "this meeting was opened in another tab",
  4412: "your session expired: press Join to come back",
};
const retry = { count: 0, giveUpAt: 0, timer: null };

function setConnected(on, text) {
  $("ptt").disabled = $("queue").disabled = !on;
  if (!on) $("mod-panel").hidden = true;
  $("status").textContent = text;
  setChip(on ? "live" : "away");
}

function wsUrl(code, user) {
  const query = new URLSearchParams({ user, session: "1" });
  const creator = creatorToken.get(code);
  if (creator) query.set("token", creator);
  const saved = loadSession(code);
  if (saved && saved.user === user && saved.resume) query.set("resume", saved.resume);
  const scheme = location.protocol === "https:" ? "wss" : "ws";
  return `${scheme}://${location.host}/ws/${encodeURIComponent(code)}?${query}`;
}

function route(m, code, user) {
  if (m.type === "audio") connectAudio(m);
  else if (m.type === "session") saveSession(code, { user, resume: m.resume, grace: m.grace });
  else {
    if (m.type === "joined") playJoin();  // me or a newcomer; a reconnection says "resumed" instead
    render(m);
  }
}

function scheduleRetry(code, user) {
  const grace = (loadSession(code)?.grace ?? 15) + 5;  // a little beyond the server's grace period
  if (!retry.giveUpAt) retry.giveUpAt = Date.now() + grace * 1000;
  if (Date.now() > retry.giveUpAt) { retry.giveUpAt = 0; showView("lobby"); return setConnected(false, "disconnected"); }
  setConnected(false, "reconnecting…");
  retry.timer = setTimeout(() => connect(code, user), Math.min(1000 * 2 ** retry.count++, 5000));
}

function onClose(ev, code, user, opened) {
  disconnectAudio();
  state.pressed = false;
  clearTimeout(state.tail);
  state.tail = null;
  if (ev.code === 4412) clearSession(code);  // expired or unknown: ask the person to join again
  if (ev.code === 4412 || FATAL.has(ev.code) || !loadSession(code)) {
    const never = "could not reach the meeting: check your connection";  // the handshake itself failed
    showView("lobby");  // back to the form, so the person can fix the name or the code
    if (ev.code === 4404) showNotice(`No meeting with the code "${code}" was found. Check the code and try again.`);
    return setConnected(false, CLOSED[ev.code] || (opened ? "disconnected" : never));
  }
  scheduleRetry(code, user);
}

export function connect(rawCode, rawUser) {
  clearTimeout(retry.timer);
  const code = ($("room").value = rawCode.trim()), user = ($("user").value = rawUser.trim().normalize("NFC"));
  const ws = (state.ws = new WebSocket(wsUrl(code, user)));
  let opened = false;
  ws.onopen = () => { opened = true; retry.count = 0; retry.giveUpAt = 0; showInUrl(code); showView("live"); setConnected(true, "connected"); };
  ws.onmessage = (ev) => state.ws === ws && route(JSON.parse(ev.data), code, user);
  ws.onclose = (ev) => state.ws === ws && onClose(ev, code, user, opened);  // an older socket's close is not news
}
