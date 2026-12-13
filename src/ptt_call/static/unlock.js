// iOS Safari keeps remote audio silent until a tap: offer the tap when the browser blocks playback (ADR 0026).
import { $ } from "./state.js";

export function watchPlayback(room, event) {
  const button = $("enable-sound");
  const show = (blocked) => { button.hidden = !blocked; };
  room.on(event, (playing) => show(!playing));
  button.onclick = async () => { await room.startAudio(); show(false); };
  room.startAudio().catch(() => show(true));
}
