// Who is talking right now, worked out on this device from the audio it already receives (or sends): nothing is asked
// of the network and nothing is sent, so showing it costs no bandwidth (ADR 0037).
import { state } from "./state.js";

const FRAME_MS = 100;
const WINDOW_MS = 1200, NEEDS = 2;  // two loud moments in a second and a bit: speech has many, silence has none
const LOUD = 0.01;
const watched = new Map();  // name -> what is listening to that person's audio
let context = null;

const level = (samples) => Math.sqrt(samples.reduce((sum, x) => sum + x * x, 0) / samples.length);

export function paintSpeaking() {
  document.querySelectorAll(".avatar[data-user]").forEach((node) => node.classList.toggle("speaking-now", state.speaking.has(node.dataset.user)));
}

function listen(name, entry) {
  entry.analyser.getFloatTimeDomainData(entry.samples);
  const now = Date.now();
  if (level(entry.samples) > LOUD) entry.loud.push(now);
  entry.loud = entry.loud.filter((at) => now - at < WINDOW_MS);
  const talking = entry.loud.length >= NEEDS && document.visibilityState === "visible";
  if (talking === state.speaking.has(name)) return;
  if (talking) state.speaking.add(name); else state.speaking.delete(name);
  paintSpeaking();
}

export function watch(name, stream) {
  unwatch(name);
  try {
    context ||= new AudioContext();
    const analyser = context.createAnalyser();
    analyser.fftSize = 1024;
    const source = context.createMediaStreamSource(stream);
    source.connect(analyser);  // listens only: it is not connected to any speaker, so nothing is heard twice
    const entry = { analyser, source, samples: new Float32Array(analyser.fftSize), loud: [] };
    entry.timer = setInterval(() => listen(name, entry), FRAME_MS);
    watched.set(name, entry);
  } catch { /* no way to measure here: nobody pulses, and nothing else is lost */ }
}

export function unwatch(name) {
  const entry = watched.get(name);
  if (!entry) return;
  clearInterval(entry.timer);
  entry.source.disconnect();
  watched.delete(name);
  if (state.speaking.delete(name)) paintSpeaking();
}

export function unwatchAll() {
  [...watched.keys()].forEach(unwatch);
  context?.close().catch(() => {});
  context = null;
}

// A page that measures before any tap has a suspended audio clock: wake it on the first tap or key.
["pointerdown", "keydown"].forEach((type) => addEventListener(type, () => context?.resume(), { passive: true }));
