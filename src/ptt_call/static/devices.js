// Checking the microphone and the camera before joining (ADR 0075). Everything stays on this device: the sound and the picture are
// only shown here, nothing is recorded or sent, and both devices are let go as soon as the test is stopped or the call is entered.
import { $ } from "./state.js";
import { t } from "./i18n.js";
import * as blur from "./blur.js";

const FRAME_MS = 60, HEARD = 0.02;  // a level (RMS) above this means a voice, or a tap, reached the microphone
const running = { mic: null, cam: null };

const say = (id, key) => { $(id).textContent = key ? t(key) : ""; };
const LABEL = { mic: ["check.mic.start", "check.mic.stop"], cam: ["check.cam.start", "check.cam.stop"] };  // the button's words: off, on
const REASONS = { NotAllowedError: "check.denied", SecurityError: "check.denied", NotFoundError: "check.none", OverconstrainedError: "check.none" };

function release(kind) {
  const found = running[kind];
  if (!found) return;
  clearInterval(found.timer);
  found.stream?.getTracks().forEach((track) => track.stop());
  found.track?.stop();
  found.context?.close().catch(() => {});
  running[kind] = null;
  if (kind === "mic") { $("check-level").style.width = "0"; $("check-meter").hidden = true; }  // the bar and the blur switch show only while their test runs
  else { found.track.detach($("check-video")); $("check-video").hidden = true; $("check-blur-row").hidden = true; }
}

function paint(kind) {  // the buttons are icons: their words are the tooltip and the accessible name
  const on = Boolean(running[kind]), button = $(`check-${kind}`), words = t(LABEL[kind][on ? 1 : 0]);
  button.setAttribute("aria-pressed", String(on));
  button.title = words;
  button.setAttribute("aria-label", words);
}

function listen(stream) {  // the level of the microphone, as a bar; and a word when it hears something
  const context = new AudioContext(), analyser = context.createAnalyser(), samples = new Float32Array(1024);
  analyser.fftSize = 1024;
  context.createMediaStreamSource(stream).connect(analyser);
  let heard = false;
  const timer = setInterval(() => {
    analyser.getFloatTimeDomainData(samples);
    const level = Math.sqrt(samples.reduce((sum, v) => sum + v * v, 0) / samples.length);
    $("check-level").style.width = `${Math.min(100, level * 400)}%`;
    if (level > HEARD && !heard) { heard = true; say("check-mic-say", "check.mic.ok"); }
  }, FRAME_MS);
  return { stream, context, timer };
}

async function startCam() {  // the same camera path as the call, so the blur is the one that will be sent
  say("check-cam-say", "check.asking");
  const track = await blur.camera();
  running.cam = { track };
  track.attach($("check-video"));
  $("check-video").hidden = false;
  $("check-blur-row").hidden = false;
  say("check-cam-say", "check.cam.ok");
}

async function start(kind) {
  say(`check-${kind}-say`, "check.asking");
  if (!navigator.mediaDevices?.getUserMedia) return say(`check-${kind}-say`, "check.secure");
  try {
    if (kind === "cam") await startCam();
    else { running.mic = listen(await navigator.mediaDevices.getUserMedia({ audio: true })); $("check-meter").hidden = false; say("check-mic-say", "check.mic.say"); }
  } catch (error) { say(`check-${kind}-say`, error.name === "BlurError" ? "blur.failed" : REASONS[error.name] || "check.failed"); }
  paint(kind);
}

function toggle(kind) {
  if (running[kind]) { release(kind); say(`check-${kind}-say`, ""); paint(kind); }
  else start(kind);
}

export function stopChecks() {  // the call is being entered, or the page is going away: both devices are let go
  ["mic", "cam"].forEach((kind) => { release(kind); say(`check-${kind}-say`, ""); paint(kind); });
}

$("check-mic").onclick = () => toggle("mic");
$("check-cam").onclick = () => toggle("cam");
addEventListener("pagehide", stopChecks);

$("check-blur").checked = blur.wanted();
$("check-blur").onchange = async (event) => {  // a preference for the call too; a camera being tested changes at once
  blur.want(event.target.checked);
  if (!running.cam) return;
  say("check-cam-say", "blur.preparing");
  try { await blur.apply(running.cam.track, event.target.checked); say("check-cam-say", "check.cam.ok"); }
  catch { blur.want(false); event.target.checked = false; say("check-cam-say", "blur.failed"); }
};
