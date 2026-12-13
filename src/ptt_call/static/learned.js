// Once a person has pressed the talk button, the instructions on it go away: they know how it works (ADR 0034).
import { state } from "./state.js";
import { syncVoice } from "./voice.js";

export function learn() {
  if (state.learned) return;
  state.learned = true;
  try { localStorage.setItem("ptt-learned", "1"); } catch { /* storage blocked: they will see the words again next time */ }
  state.refresh();
  syncVoice();  // from now on the page may listen for a voice while the microphone is off
}
