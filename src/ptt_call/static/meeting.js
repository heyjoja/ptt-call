// Creating and joining a meeting from the page, and opening a shared link.
import { $, me } from "./state.js";
import { connect } from "./connection.js";
import { creatorToken, loadSession, showInUrl } from "./session.js";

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

async function createMeeting() {
  const { code, token } = await (await fetch("/meetings", { method: "POST" })).json();
  creatorToken.set(code, token);
  $("room").value = code;
  showInUrl(code);
  $("user").focus();
}

$("create").onclick = createMeeting;
$("join").onsubmit = (event) => { event.preventDefault(); connect($("room").value, me()); };
openSharedLink();
