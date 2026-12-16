// Creating and joining a meeting from the page, and opening a shared link.
import { $, me } from "./state.js";
import { connect } from "./connection.js";
import { creatorToken, loadSession } from "./session.js";
import { setMode } from "./ui.js";
import { ready } from "./preload.js";
import { t } from "./i18n.js";

const LINK = /^\/m\/([A-Za-z0-9_-]{1,32})$/;  // the shareable link: /m/<code>

function openSharedLink() {
  const match = location.pathname.match(LINK);
  if (!match) return;
  const code = match[1], saved = loadSession(code);
  $("room").value = code;
  if (!saved) return $("user").focus();  // only the name is missing
  $("user").value = saved.user;
  connect(code, saved.user);  // a refresh: back in without clicking anything (ADR 0017)
}

const say = (text) => { $("status").textContent = text; };

const FIELDS = [["new-turn", "turn_limit"], ["new-claim", "claim_limit"]];
const chosenRules = () => ({ ...Object.fromEntries(FIELDS.filter(([id]) => $(id).value !== "").map(([id, key]) => [key, Number($(id).value)])), mode: document.querySelector('input[name="new-mode"]:checked')?.value || "open" });  // how the meeting starts: open microphones (the default) or push to talk (ADR 0124)
const chosenAbout = () => {  // the title and the agenda are optional: only what was written is sent
  const title = $("new-title").value.trim(), agenda = $("new-agenda").value.split("\n").map((line) => line.trim()).filter(Boolean).slice(0, 20);
  return { ...(title ? { title } : {}), ...(agenda.length ? { agenda } : {}) };
};

// "Start the meeting" creates one with the chosen rules and walks you in as its creator (the name comes first).
async function createMeeting() {
  const name = me().trim();
  if (!name) { say(t("meeting.typeName")); return $("user").focus(); }
  if (!FIELDS.every(([id]) => $(id).reportValidity())) return;  // a silly rule: the browser says what is wrong
  try {
    const reply = await fetch("/meetings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...chosenRules(), ...chosenAbout() }) });
    if (!reply.ok) throw new Error(String(reply.status));
    const { code, token } = await reply.json();
    creatorToken.set(code, token);
    connect(code, name);
  } catch {
    say(t("meeting.createFailed"));
  }
}

$("create-open").onclick = () => setMode("create");  // the rules form appears only now
$("create-back").onclick = () => setMode("choose");
$("create").onclick = createMeeting;
$("join").onsubmit = (event) => { event.preventDefault(); connect($("room").value, me()); };
ready.then(openSharedLink);  // on a slow link the saved session rejoins only after the tools are in
