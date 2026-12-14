// The camera (ADR 0061): anyone may show theirs, the floor is only for the microphone. A person's video replaces the
// initials in their tile. The LiveKit client library is the one audio.js already loads.
import { $, me, state } from "./state.js";
import { t } from "./i18n.js";
import { renderRoster } from "./roster.js";
import * as blur from "./blur.js";
import { ownCameraIs } from "./saver.js";

const videos = new Map();  // person -> their <video>, kept so every redraw of the tiles can put it back
let room = null, on = false;
const button = $("camera"), blurButton = $("blur");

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
  const blurWords = t(blur.wanted() ? "blur.off" : "blur.on");
  blurButton.hidden = !on;  // the blur is for a camera that is on
  blurButton.setAttribute("aria-pressed", String(blur.wanted()));
  blurButton.title = blurWords; blurButton.setAttribute("aria-label", blurWords);
}

const source = () => window.LivekitClient.Track.Source.Camera;

async function turnOn() {
  const track = await blur.camera();  // blurred before its first frame when the person wants it (ADR 0076)
  try { await room.localParticipant.publishTrack(track, { source: source() }); } catch (error) { track.stop(); throw error; }
}

async function turnOff() {  // the camera is let go, not just muted: its light goes off
  const track = room.localParticipant.getTrackPublication(source())?.track;
  if (track) await room.localParticipant.unpublishTrack(track, true);
}

async function toggle() {
  const next = !on;  // decided now: an event during the wait can change `on` underneath
  ownCameraIs(next);  // before the camera is published: with a weak connection the others' cameras stop first (ADR 0077)
  try { await (next ? turnOn() : turnOff()); on = next; }
  catch (error) { $("status").textContent = t(error.name === "BlurError" ? "blur.failed" : "camera.denied"); }  // no camera, refused, or the blur could not start
  ownCameraIs(on);  // what really happened
  if (!on) setVideo(me(), null);
  paint();
}

async function toggleBlur() {  // applies at once to a camera that is on; otherwise it is for the next time
  blur.want(!blur.wanted());
  const track = room.localParticipant.getTrackPublication(source())?.track;
  try { if (track) await blur.apply(track, blur.wanted()); }
  catch { blur.want(false); await turnOff(); on = false; ownCameraIs(false); setVideo(me(), null); $("status").textContent = t("blur.failed"); }  // never leave the raw picture going out
  paint();
}

export function watchCamera(connected, RoomEvent) {
  room = connected;
  button.hidden = false;
  button.onclick = toggle;
  blurButton.onclick = toggleBlur;
  const isCamera = (publication) => publication.source === "camera";
  room.on(RoomEvent.TrackSubscribed, (track, _publication, who) => { if (track.kind === "video") setVideo(who.identity, track); });
  room.on(RoomEvent.TrackUnsubscribed, (track, _publication, who) => { if (track.kind === "video") setVideo(who.identity, null); });
  room.on(RoomEvent.LocalTrackPublished, (publication) => { if (isCamera(publication)) setVideo(me(), publication.track); });
  room.on(RoomEvent.LocalTrackUnpublished, (publication) => { if (isCamera(publication)) { setVideo(me(), null); ownCameraIs(false); on = false; paint(); } });
  room.on(RoomEvent.TrackMuted, (publication, who) => { if (isCamera(publication)) setVideo(who.identity, null); });  // somebody turned theirs off: their tile goes back to its initials
  room.on(RoomEvent.TrackUnmuted, (publication, who) => { if (isCamera(publication) && publication.track) setVideo(who.identity, publication.track); });
  room.on(RoomEvent.Disconnected, () => { button.hidden = blurButton.hidden = true; on = false; videos.clear(); paint(); });
  paint();
}
