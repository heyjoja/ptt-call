// The camera (ADR 0061): anyone may show theirs, the floor is only for the microphone. A person's video replaces the
// initials in their tile. The LiveKit client library is the one audio.js already loads.
import { $, me, state } from "./state.js";
import { t } from "./i18n.js";
import { renderRoster } from "./roster.js";

const videos = new Map();  // person -> their <video>, kept so every redraw of the tiles can put it back
let room = null, on = false;
const button = $("camera");

export const videoOf = (user) => videos.get(user);

function setVideo(user, track) {
  videos.get(user)?.remove();
  if (track) {
    const el = track.attach();
    el.muted = true;  // the sound arrives through the audio element, never through this one
    el.className = user === me() ? "cam mine" : "cam";
    videos.set(user, el);
  } else videos.delete(user);
  if (state.last) renderRoster(state.last);
}

function paint() {
  button.setAttribute("aria-pressed", String(on));
  const words = t(on ? "camera.off" : "camera.on");
  button.title = words; button.setAttribute("aria-label", words);
}

async function toggle() {
  try { await room.localParticipant.setCameraEnabled(!on); on = !on; }
  catch { $("status").textContent = t("camera.denied"); }  // no camera, or the person said no
  if (!on) setVideo(me(), null);  // the tile goes back to its initials even if the library only muted the track
  paint();
}

export function watchCamera(connected, RoomEvent) {
  room = connected;
  button.hidden = false;
  button.onclick = toggle;
  const isCamera = (publication) => publication.source === "camera";
  room.on(RoomEvent.TrackSubscribed, (track, _publication, who) => { if (track.kind === "video") setVideo(who.identity, track); });
  room.on(RoomEvent.TrackUnsubscribed, (track, _publication, who) => { if (track.kind === "video") setVideo(who.identity, null); });
  room.on(RoomEvent.LocalTrackPublished, (publication) => { if (isCamera(publication)) setVideo(me(), publication.track); });
  room.on(RoomEvent.LocalTrackUnpublished, (publication) => { if (isCamera(publication)) setVideo(me(), null); });
  room.on(RoomEvent.TrackMuted, (publication, who) => { if (isCamera(publication)) setVideo(who.identity, null); });  // somebody turned theirs off: their tile goes back to its initials
  room.on(RoomEvent.TrackUnmuted, (publication, who) => { if (isCamera(publication) && publication.track) setVideo(who.identity, publication.track); });
  room.on(RoomEvent.Disconnected, () => { button.hidden = true; on = false; videos.clear(); paint(); });
  paint();
}
