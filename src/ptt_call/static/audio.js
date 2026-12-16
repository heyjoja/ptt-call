// LiveKit audio: hear the speaker, and publish the microphone only while we hold the floor.
// The server decides who may publish (ADR 0011); this module only follows it.
import { $, me, state } from "./state.js";
import { loadLiveKit } from "./livekit_loader.js";
import { onLanguage, t } from "./i18n.js";
import { route } from "./speaker.js";
import { micAllowed } from "./voice.js";
import { unwatch, unwatchAll, watch } from "./speaking.js";
import { watchPlayback } from "./unlock.js";
import { listenForAimee } from "./aimee.js";
import { watchCamera } from "./camera.js";
import { watchScreens } from "./share.js";
import { watchSaver } from "./saver.js";
import { slowLink } from "./link.js";
import { stopLevel, trackLevel } from "./mic_level.js";

const players = new Map();  // track sid -> { el, track } for every speaker we hear
const SETTLE_MS = 160;  // once the mic is published, let the listeners' side catch up before saying "speak now" (ADR 0019 had 300; ADR 0078)
const GIVE_UP_MS = 8000;  // how long to keep trying while the server's publish permission is on its way
const WARM_MS = 3000;  // after a turn the microphone device stays open this long, for a quick next turn
const CAPTURE = { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true };
let room = null, active = false, wanted = false, readyAt = 0, failed = false;

let describe = () => t("audio.state.notConfigured");  // what the status line says, as a function so it follows the language
const show = (fn) => { describe = fn; $("audio-status").textContent = t("audio.line", { state: describe() }); };
onLanguage(() => show(describe));
show(describe);

function renderAudio() {
  if (!room) return;
  show(() => {
    const heard = [...players.values()].map(({ el }) => el.dataset.speaker);
    const parts = [active && t("audio.micOn"), heard.length && t("audio.hearing", { names: heard.join(", ") })].filter(Boolean);
    return parts.join(" · ") || t("audio.state.connected");
  });
}

function onSubscribed(track, _publication, participant) {
  if (track.kind !== "audio") return;
  const el = track.attach();
  el.dataset.speaker = participant.identity;
  document.body.append(el);
  route(el);  // on a phone, to the loudspeaker or the earpiece, as the person chose
  players.set(track.sid, { el, track });
  watch(participant.identity, track.mediaStream);  // who is talking is measured on this device, from audio already here
  renderAudio();
}

function onUnsubscribed(track, _publication, participant) {
  unwatch(participant.identity);
  track.detach().forEach((el) => el.remove());
  players.delete(track.sid);
  renderAudio();
}

// Voice, not music: mono Opus capped at `bitrate`, no RED (it doubles the data), DTX on so pauses cost
// almost nothing. Measured: ~75 kbps with the library defaults vs ~12 kbps at 16 kbps (ADR 0015).
const roomOptions = (bitrate) => ({
  publishDefaults: { audioPreset: { maxBitrate: bitrate }, red: false, dtx: true, forceStereo: false },
  audioCaptureDefaults: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  videoCaptureDefaults: { resolution: { width: 640, height: 480, frameRate: 24 } },  // small thumbnails: more would only cost bandwidth
  adaptiveStream: slowLink(),  // only on a slow link do viewers get the layer their tile needs; on a good one, the best (ADR 0128)
  dynacast: true,  // the sender stops encoding layers nobody is watching: nobody loses quality
});

export async function connectAudio({ url, token, bitrate = 16000 }) {
  show(() => t("audio.state.loading"));
  const { Room, RoomEvent } = (await loadLiveKit().catch(() => null)) || {};
  if (!Room) return void show(() => t("audio.state.missing"));
  show(() => t("audio.state.connecting"));
  room = new Room(roomOptions(bitrate));
  room.on(RoomEvent.TrackSubscribed, onSubscribed);
  room.on(RoomEvent.TrackUnsubscribed, onUnsubscribed);
  watchPlayback(room, RoomEvent.AudioPlaybackStatusChanged);
  room.on(RoomEvent.ParticipantPermissionsChanged, (_before, person) => { if (person.isLocal) wake?.(); });  // the floor's publish right has arrived: no more waiting
  room.on(RoomEvent.Disconnected, () => show(() => t("audio.state.disconnected")));
  watchCamera(room, RoomEvent);
  watchScreens(room, RoomEvent);
  watchSaver(room, RoomEvent);
  try {
    await room.connect(url, token);
    renderAudio();
  } catch {
    // Typical cause: the server hands out ws://localhost:... and "localhost" is this computer, not the host.
    show(() => t("audio.state.cannot", { host: new URL(url).host }));
  }
}

export function disconnectAudio() {
  unwatchAll();
  listenForAimee(false);
  track?.stop(); track = null;
  stopLevel();
  if (room) room.disconnect();
  room = null; active = wanted = false;
  players.clear();
}

// True once a speaker can start talking and be heard: the mic is published and the listeners had a moment.
export const micReady = () => !room || (active && Date.now() >= readyAt);
export const micFailed = () => failed;

// The microphone of the turn. The device is opened when the button is pressed, while the server is still answering, and kept open a few
// seconds after the turn; the track is published the moment the server's permission arrives, and unpublished when the turn ends.
let track = null, opening = null, cooling = 0, wake = null;

const alive = () => track?.mediaStreamTrack.readyState === "live";

function open() {
  clearTimeout(cooling);
  if (alive()) return Promise.resolve(track);
  opening ||= window.LivekitClient.createLocalAudioTrack(CAPTURE).then((made) => { track = made; return made; }).finally(() => { opening = null; });
  return opening;
}

function cool() {  // the device is let go a few seconds after it was last needed
  clearTimeout(cooling);
  cooling = setTimeout(() => { track?.stop(); track = null; }, WARM_MS);
}

export function warmMic() {  // called as the button goes down: the device opens while the server is still answering
  if (room && !active) open().then(cool, () => {});
}

const waitPermission = () => new Promise((resolve) => { wake = resolve; setTimeout(resolve, 100); });  // the event, or a short look again

async function startMic() {
  const source = window.LivekitClient.Track.Source.Microphone;
  const mine = await open();
  for (const end = Date.now() + GIVE_UP_MS; wanted && Date.now() < end; ) {
    try { await room.localParticipant.publishTrack(mine, { source }); return true; }
    catch { await waitPermission(); }  // the publish permission may still be on its way from the server
  }
  return false;
}

async function stopMic() {
  const source = window.LivekitClient.Track.Source.Microphone;
  const published = room.localParticipant.getTrackPublication(source)?.track;
  if (published) await room.localParticipant.unpublishTrack(published, false).catch(() => {});  // the device stays open for the next turn
  cool();
}

// Called with true while the server says we hold the floor, false otherwise.
export async function syncMic(want) {
  wanted = want;
  if (!room || active === want) return;
  failed = false;
  try {
    if (want) active = await startMic(); else { await stopMic(); active = false; }
  } catch { active = false; }
  if (want && active) { micAllowed(); watchOwnMic(true); listenForAimee(true); trackLevel(track.mediaStream); }
  if (!want) { watchOwnMic(false); listenForAimee(false); stopLevel(); }
  failed = want && !active && wanted === want;  // gave up while still wanted
  if (failed) cool();
  if (active && want) announceWhenReady();
  renderAudio();
  state.refresh();
}

function watchOwnMic(on) {  // my own avatar pulses while my voice is going out
  const source = window.LivekitClient?.Track?.Source?.Microphone;
  const stream = on && room?.localParticipant.getTrackPublication(source)?.track?.mediaStream;
  if (stream) watch(me(), stream); else unwatch(me());
}

function announceWhenReady() {
  readyAt = Date.now() + SETTLE_MS;
  setTimeout(() => { state.refresh(); if (wanted && micReady()) navigator.vibrate?.(40); }, SETTLE_MS + 10);
}

// Test seam: lets the E2E suite measure what we hear and try to publish against the server's lock.
window.pttAudio = {
  room: () => room,
  stats: async () => Promise.all([...players.values()].map(async ({ el, track }) => {
    const rtp = (await track.getReceiverStats()) || {};
    return { speaker: el.dataset.speaker, bytes: rtp.bytesReceived ?? 0 };
  })),
  forcePublish: async () => {
    try { await room.localParticipant.setMicrophoneEnabled(true); return "published"; }
    catch (error) { return "denied: " + error.message; }
  },
};
