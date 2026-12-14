// The WebSocket to the meeting: connecting, and coming back by itself after a drop (ADR 0017).
import { gotSnapshot } from "./snapshot.js";
import { gotYou } from "./poll.js";
import { gotNotes, gotSaved } from "./notes.js";
import { $, state } from "./state.js";
import { render } from "./render.js";
import { setChip, showNotice, showView } from "./ui.js";
import { playJoin } from "./sound.js";
import { connectAudio, disconnectAudio } from "./audio.js";
import { gotPong, probe, setBeat } from "./liveness.js";
import { applyLevels, forgetSignals } from "./signal.js";
import { t } from "./i18n.js";
import { handleBoard, isBoardMessage } from "./board_net.js";
import { resetBoard } from "./board_state.js";
import { dropAllCursors, dropCursor } from "./cursors.js";
import { enteredMeeting, startEntering, stopEntering } from "./entering.js";
import { hideQuality } from "./link_quality.js";
import { creatorToken, loadSession, saveSession, clearSession, showInUrl } from "./session.js";

// Close codes where trying again makes no sense.
const FATAL = new Set([1008, 4400, 4403, 4404, 4409, 4410, 4411]);
const CLOSED = {  // why a connection was refused or ended, by message key
  4400: "close.4400",
  4404: "close.4404",
  4403: "close.4403",
  4409: "close.4409",
  4410: "close.4410",
  4411: "close.4411",
  4412: "close.4412",
};
const retry = { count: 0, giveUpAt: 0, timer: null };

function setConnected(on, text) {
  $("ptt").disabled = $("queue").disabled = !on;
  if (!on) { $("mod-panel").hidden = true; $("end-meeting").hidden = true; hideQuality(); }  // nothing to end once out of the meeting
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
  if (m.type === "snapshot") return gotSnapshot(m);
  if (m.type === "poll_you") return gotYou(m);
  if (m.type === "notes") return gotNotes(m);
  if (m.type === "notes_saved") return gotSaved(m);
  if (m.type === "pong") return gotPong(m.id);
  if (m.type === "signal") return applyLevels(m.levels);
  if (isBoardMessage(m)) return handleBoard(m);
  if (m.type === "left") dropCursor(m.user);  // their mouse goes with them
  if (m.type === "audio") connectAudio(m);
  else if (m.type === "session") { setBeat(m.beat); saveSession(code, { user, resume: m.resume, grace: m.grace, beat: m.beat }); }
  else {
    if (m.type === "joined") playJoin();  // me or a newcomer; a reconnection says "resumed" instead
    render(m);
  }
}

function scheduleRetry(code, user) {
  const grace = (loadSession(code)?.grace ?? 15) + 5;  // a little beyond the server's grace period
  if (!retry.giveUpAt) retry.giveUpAt = Date.now() + grace * 1000;
  if (Date.now() > retry.giveUpAt) { retry.giveUpAt = 0; stopEntering(); showView("lobby"); return setConnected(false, t("status.disconnected")); }
  setConnected(false, t("status.reconnecting"));
  retry.timer = setTimeout(() => connect(code, user), Math.min(1000 * 2 ** retry.count++, 5000));
}

function onClose(ev, code, user, opened) {
  disconnectAudio();
  forgetSignals();
  state.pressed = state.micOpen = false;
  clearTimeout(state.tail);
  state.tail = null;
  if (ev.code === 4412) clearSession(code);  // expired or unknown: ask the person to join again
  if (ev.code === 4412 || FATAL.has(ev.code) || !loadSession(code)) {
    stopEntering();  // refused: nobody waits behind an animation to read why
    const never = t("close.never");  // the handshake itself failed
    showView("lobby");  // back to the form, so the person can fix the name or the code
    if (ev.code === 4404) showNotice(t("notice.text", { code }), code);
    return setConnected(false, CLOSED[ev.code] ? t(CLOSED[ev.code]) : opened ? t("status.disconnected") : never);
  }
  scheduleRetry(code, user);
}

export function connect(rawCode, rawUser) {
  clearTimeout(retry.timer);
  if (document.body.dataset.view === "lobby") startEntering();  // the first entry only; a reconnection does not show the screen
  const code = ($("room").value = rawCode.trim()), user = ($("user").value = rawUser.trim().normalize("NFC"));
  setBeat(loadSession(code)?.beat);  // a refresh keeps the period the server asked for
  const ws = (state.ws = new WebSocket(wsUrl(code, user)));
  let opened = false;
  let announced = false;  // a meeting that refuses us never becomes the page's address or its view (ADR 0082)
  ws.onopen = () => { opened = true; resetBoard(); dropAllCursors(); retry.count = 0; retry.giveUpAt = 0; probe(); };
  ws.onmessage = (ev) => {
    if (state.ws !== ws) return;
    if (!announced) { announced = true; showInUrl(code); showView("live"); setConnected(true, t("status.connected")); enteredMeeting(); }  // the first word from the server: we are in
    route(JSON.parse(ev.data), code, user);
  };
  state.drop = () => { ws.onmessage = ws.onclose = null; ws.close(); onClose({ code: 4000 }, code, user, opened); };  // dead link: reconnect now
  ws.onclose = (ev) => state.ws === ws && onClose(ev, code, user, opened);  // an older socket's close is not news
}
