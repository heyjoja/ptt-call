// LiveKit audio: hear the speaker, and publish the microphone only while we hold the floor.
// The server decides who may publish (ADR 0011); this module only follows it.
import { $ } from "./state.js";

const players = new Map();  // track sid -> { el, track } for every speaker we hear
let room = null, active = false, wanted = false;

const lk = () => window.LivekitClient;
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function renderAudio() {
  if (!room) return;
  const heard = [...players.values()].map(({ el }) => el.dataset.speaker);
  const parts = [active && "Microphone on", heard.length && `Hearing ${heard.join(", ")}`].filter(Boolean);
  $("audio-status").textContent = "Audio: " + (parts.join(" · ") || "connected");
}

function onSubscribed(track, _publication, participant) {
  if (track.kind !== "audio") return;
  const el = track.attach();
  el.dataset.speaker = participant.identity;
  document.body.append(el);
  players.set(track.sid, { el, track });
  renderAudio();
}

function onUnsubscribed(track) {
  track.detach().forEach((el) => el.remove());
  players.delete(track.sid);
  renderAudio();
}

// Voice, not music: mono Opus capped at `bitrate`, no RED (it doubles the data), DTX on so pauses cost
// almost nothing. Measured: ~75 kbps with the library defaults vs ~12 kbps at 16 kbps (ADR 0015).
const roomOptions = (bitrate) => ({
  publishDefaults: { audioPreset: { maxBitrate: bitrate }, red: false, dtx: true, forceStereo: false },
  audioCaptureDefaults: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
});

export async function connectAudio({ url, token, bitrate = 16000 }) {
  const { Room, RoomEvent } = lk() || {};
  if (!Room) return void ($("audio-status").textContent = "Audio: library missing");
  $("audio-status").textContent = "Audio: connecting…";
  room = new Room(roomOptions(bitrate));
  room.on(RoomEvent.TrackSubscribed, onSubscribed);
  room.on(RoomEvent.TrackUnsubscribed, onUnsubscribed);
  room.on(RoomEvent.Disconnected, () => ($("audio-status").textContent = "Audio: disconnected"));
  try {
    await room.connect(url, token);
    renderAudio();
  } catch {
    // Typical cause: the server hands out ws://localhost:... and "localhost" is this computer, not the host.
    $("audio-status").textContent = `Audio: cannot reach the audio server (${new URL(url).host}) from this computer`;
  }
}

export function disconnectAudio() {
  if (room) room.disconnect();
  room = null; active = wanted = false;
  players.clear();
}

// Called with true while the server says we hold the floor, false otherwise.
export async function syncMic(want) {
  wanted = want;
  if (!room || active === want) return;
  for (let attempt = 0; attempt < 15 && wanted === want; attempt++) {
    try { await room.localParticipant.setMicrophoneEnabled(want); active = want; break; }
    catch { await sleep(200); }  // the publish permission may still be on its way from the server
  }
  renderAudio();
}

// Test seam: lets the E2E suite measure what we hear and try to publish against the server's lock.
window.pttAudio = {
  stats: async () => Promise.all([...players.values()].map(async ({ el, track }) => {
    const rtp = (await track.getReceiverStats()) || {};
    return { speaker: el.dataset.speaker, bytes: rtp.bytesReceived ?? 0 };
  })),
  forcePublish: async () => {
    try { await room.localParticipant.setMicrophoneEnabled(true); return "published"; }
    catch (error) { return "denied: " + error.message; }
  },
};
