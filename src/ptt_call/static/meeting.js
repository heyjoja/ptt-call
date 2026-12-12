// Creating and joining a meeting, and the WebSocket lifecycle.
import { $, me, state } from "./state.js";
import { render } from "./render.js";
import { connectAudio, disconnectAudio } from "./audio.js";

const LINK = /^\/m\/([A-Za-z0-9_-]{1,32})$/;  // the shareable link: /m/<code>
const showInUrl = (code) => history.replaceState(null, "", "/m/" + encodeURIComponent(code));

function openSharedLink() {
  const match = location.pathname.match(LINK);
  if (!match) return;
  $("room").value = match[1];
  $("user").focus();  // only the name is missing
}

const CLOSED = { 4404: "meeting not found", 4403: "invalid creator token", 4409: "name already taken", 4410: "the meeting was ended" };

// The creator token (secret) is kept per meeting code so a refresh keeps the main-moderator role.
const tokens = {
  get: (code) => { try { return localStorage.getItem("ptt:" + code); } catch { return null; } },
  set: (code, token) => { try { localStorage.setItem("ptt:" + code, token); } catch { /* private mode */ } },
};

function setConnected(on, text) {
  $("ptt").disabled = $("queue").disabled = !on;
  if (!on) $("mod-panel").hidden = true;
  $("status").textContent = text;
}

async function createMeeting() {
  const { code, token } = await (await fetch("/meetings", { method: "POST" })).json();
  tokens.set(code, token);
  $("room").value = code;
  showInUrl(code);
  $("user").focus();
}

function joinUrl(code) {
  const query = new URLSearchParams({ user: me() });
  if (tokens.get(code)) query.set("token", tokens.get(code));
  const scheme = location.protocol === "https:" ? "wss" : "ws";
  return `${scheme}://${location.host}/ws/${encodeURIComponent(code)}?${query}`;
}

const route = (m) => (m.type === "audio" ? connectAudio(m) : render(m));

function join(event) {
  event.preventDefault();
  const code = $("room").value;
  const ws = (state.ws = new WebSocket(joinUrl(code)));
  ws.onopen = () => { showInUrl(code); setConnected(true, "connected"); };
  ws.onclose = (ev) => { disconnectAudio(); setConnected(false, CLOSED[ev.code] || "disconnected"); };
  ws.onmessage = (ev) => route(JSON.parse(ev.data));
}

openSharedLink();
$("create").onclick = createMeeting;
$("join").onsubmit = join;
