// Calling Aimee by voice (ADR 0057). Recognition runs on the moderator's own device and only while their microphone is
// live, so nothing is paid while nobody says her name. "Aimee, <command>" sends that one command and she is sent into
// the call to answer once; "Aimee, stop" cuts her off. A command is never a loose word: it always carries her name.
import { me, send, state } from "./state.js";
import { lang } from "./i18n.js";

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;  // Chrome, Edge, Safari; not Firefox
// Her name as a transcription writes it: Aimee or Amy in English, Eimi as Spanish speakers say it.
const NAME = /(?<![\p{L}])(?:a+i?m+(?:[eé]e?|[iy]e?)|ei?m+[iy]|e+m+[iy])(?![\p{L}])/iu;
const STRONG = /(?<![\p{L}])(?:stop|silencio|c[aá]llate|calla|shut up|quiet|enough|gracias|thanks|thank you|suficiente|that'?s all|nada m[aá]s|cancela|cancel|basta)(?![\p{L}])/iu;
const WEAK_END = /(?<![\p{L}])(?:para|par[aá]|parar|ya)\W*$/iu;  // everyday Spanish: only as the last word
const STOP_GAP_MS = 3000;
let rec = null, wanted = false, lastCommand = "", lastStop = 0;

export const isStop = (text) => NAME.test(text) && (STRONG.test(text) || WEAK_END.test(text));
const isModerator = () => ["main", "moderator"].includes(state.last?.roles?.[me()]);
const available = () => Boolean(state.last?.reserved?.length) && isModerator();  // a meeting with a voice agent

function handle(result) {
  const text = result[0].transcript.trim();
  if (isStop(text)) {  // even half heard: the sooner she stops the better
    if (Date.now() - lastStop > STOP_GAP_MS) { lastStop = Date.now(); send("aimee_stop"); }
    return;
  }
  const hit = result.isFinal && NAME.exec(text);
  if (!hit) return;
  const command = text.slice(hit.index + hit[0].length).replace(/^[\s,.:;!¡?¿-]+/, "").trim();
  if (command && command !== lastCommand) { lastCommand = command; send("aimee", { text: command }); }
}

function start() {
  if (rec || !Recognition) return;
  rec = new Recognition();
  rec.continuous = true;
  rec.interimResults = true;
  rec.lang = lang() === "es" ? "es-ES" : "en-US";
  rec.onresult = (event) => { for (let i = event.resultIndex; i < event.results.length; i++) handle(event.results[i]); };
  rec.onend = () => { rec = null; if (wanted) start(); };  // the browser ends it after a silence: go on while the microphone is live
  rec.onerror = () => {};  // denied or offline: nothing to do, the meeting is unaffected
  try { rec.start(); } catch { rec = null; }
}

// Called with whether the person's microphone is live now.
export function listenForAimee(micLive) {
  wanted = micLive && available();
  if (wanted) start();
  else { const old = rec; rec = null; old?.stop(); }
}
