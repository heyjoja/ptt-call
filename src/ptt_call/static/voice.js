// Notices that the person is talking while their microphone is off, so the talk button can blink (ADR 0034).
// The sound is only measured on this device to make a yes/no: nothing is recorded and nothing is sent.
import { me, state } from "./state.js";

const FRAME_MS = 100;
const WINDOW_MS = 1500, NEEDS = 3;  // speech has many loud moments a second; a knock on the desk has one
const ABSOLUTE = 0.015, ABOVE_BACKGROUND = 3;  // loud enough on its own, and well above the room's usual noise
let stream = null, context = null, timer = null, background = 0.004, loud = [];

const level = (samples) => Math.sqrt(samples.reduce((sum, x) => sum + x * x, 0) / samples.length);

function listen(analyser, samples) {
  analyser.getFloatTimeDomainData(samples);
  const now = Date.now(), heard = level(samples), isLoud = heard > Math.max(ABSOLUTE, background * ABOVE_BACKGROUND);
  if (isLoud) loud.push(now);
  else background = 0.95 * background + 0.05 * heard;  // the background is learned from quiet moments only
  loud = loud.filter((at) => now - at < WINDOW_MS);
  const talking = loud.length >= NEEDS;
  if (talking !== state.voice) { state.voice = talking; state.refresh(); }
}

async function start() {
  if (stream) return;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: false } });
    context = new AudioContext();
    const analyser = context.createAnalyser();
    analyser.fftSize = 1024;
    context.createMediaStreamSource(stream).connect(analyser);
    const samples = new Float32Array(analyser.fftSize);
    timer = setInterval(() => listen(analyser, samples), FRAME_MS);
  } catch { stop(); }  // no microphone, or refused: the hint simply stays off
}

function stop() {
  clearInterval(timer);
  stream?.getTracks().forEach((track) => track.stop());
  context?.close().catch(() => {});
  stream = context = timer = null;
  loud = [];
  if (state.voice) { state.voice = false; state.refresh(); }
}

// Only for someone who has already used the button and already allowed the microphone: it never asks, and it stops
// when the page is hidden so the browser's "microphone in use" sign is not left on for nothing.
const hintOff = () => { try { return localStorage.getItem("ptt-voice-hint") === "0"; } catch { return false; } };  // the person's own off switch

export function syncVoice() {
  const wanted = !hintOff() && state.learned && state.micAllowed && document.body.dataset.view === "live" && document.visibilityState === "visible";
  if (wanted) start(); else stop();
}

export function micAllowed() { state.micAllowed = true; syncVoice(); }  // the first successful publish proves it, even where the browser cannot say

export function shouldBlink(m) {
  if (!state.voice) return false;
  if (m.duplex) return !state.micOpen;
  const theirVoiceOnOurSpeakers = m.holder && m.holder !== me();
  return !(state.mine.holder && state.pressed) && !theirVoiceOnOurSpeakers;
}

navigator.permissions?.query({ name: "microphone" }).then((permission) => {
  const read = () => { state.micAllowed = permission.state === "granted"; syncVoice(); };
  permission.onchange = read;
  read();
}).catch(() => {});  // not every browser can say; then the first publish tells us
document.addEventListener("visibilitychange", syncVoice);
// A page that starts listening before any tap has a suspended audio clock: wake it on the first tap or key.
["pointerdown", "keydown"].forEach((type) => addEventListener(type, () => context?.resume(), { passive: true }));
window.pttVoice = { active: () => stream !== null };  // test seam
