// Saving the network of somebody with a weak connection (ADR 0077). While a person's camera is on and their connection is weak,
// the cameras of everybody else are not sent to them: sending theirs matters more than receiving the rest. Sound and shared
// screens keep coming. Cameras come back when the connection has been good for a while, or when they turn their own off.
import { $ } from "./state.js";
import { weakLink } from "./link_quality.js";

const TICK_MS = 2000, ENTER = 2, LEAVE = 10;  // in a row: 4 s of weak link before pausing, 20 s of good link before the cameras return
let room = null, poor = false, ownCamera = false, paused = false, bad = 0, good = 0, started = false;

export const isPaused = () => paused;

function apply() {  // every camera of somebody else is subscribed, or not
  for (const person of room?.remoteParticipants.values() ?? [])
    for (const publication of person.videoTrackPublications.values()) if (publication.source === "camera") publication.setSubscribed(!paused);
}

function set(value) {
  if (value === paused) return;
  paused = value;
  apply();
  $("saver").hidden = !paused;
}

export function evaluate() {
  if (poor || weakLink()) { bad++; good = 0; } else { good++; bad = 0; }
  if (!paused && ownCamera && bad >= ENTER) set(true);
  else if (paused && (!ownCamera || good >= LEAVE)) set(false);
}

export function ownCameraIs(on) {  // called as the person turns their camera on or off: before it is published, so nothing is wasted
  ownCamera = on;
  if (!on) set(false);
  else if (bad >= ENTER) set(true);
}

export function watchSaver(connected, RoomEvent) {
  room = connected;
  room.on(RoomEvent.ConnectionQualityChanged, (quality, person) => { if (person.isLocal) poor = quality === "poor" || quality === "lost"; });
  room.on(RoomEvent.TrackPublished, (publication) => { if (paused && publication.source === "camera") publication.setSubscribed(false); });  // a camera that appears while paused
  room.on(RoomEvent.Disconnected, () => { poor = false; set(false); room = null; });
  if (!started) { started = true; setInterval(evaluate, TICK_MS); }
}

window.pttSaver = { force: (value) => { poor = value; } };  // test seam: pretend LiveKit judged the connection poor
