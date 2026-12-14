// Background blur (ADR 0076): the person stays sharp and what is behind them is blurred, on this device and before anything is sent,
// so what is behind the person never leaves it. It is LiveKit's track processor with MediaPipe's person segmentation, and every
// file it needs is served from /static/vendor: nothing is fetched from anybody else. It is loaded only the first time it is wanted.
import { loadLiveKit } from "./livekit_loader.js";

const KEY = "ptt-blur", RADIUS = 16, SIZE = { width: 640, height: 480, frameRate: 24 };
const ASSETS = { tasksVisionFileSet: "/static/vendor/mediapipe/wasm", modelAssetPath: "/static/vendor/mediapipe/selfie_segmenter.tflite" };
let library = null;

export const wanted = () => { try { return localStorage.getItem(KEY) === "1"; } catch { return false; } };
export const want = (on) => { try { localStorage.setItem(KEY, on ? "1" : "0"); } catch { /* a private window: only this visit */ } };

async function load() {
  await loadLiveKit();  // the processors ask it for its logger (vendor/livekit-client-shim.js)
  library ||= await import("/static/vendor/livekit-track-processors.mjs");
  return library;
}

export async function supported() { try { return (await load()).supportsBackgroundProcessors(); } catch { return false; } }

async function blurrer() {
  return (await load()).BackgroundProcessor({ mode: "background-blur", blurRadius: RADIUS, assetPaths: ASSETS });
}

export async function apply(track, on) {  // throws when the blur cannot start: the caller must not let the raw picture through
  if (on) await track.setProcessor(await blurrer());
  else await track.stopProcessor();
}

export async function camera() {
  await loadLiveKit();
  const track = await window.LivekitClient.createLocalVideoTrack({ resolution: SIZE });
  if (!wanted()) return track;
  try { await apply(track, true); } catch { track.stop(); throw Object.assign(new Error("blur"), { name: "BlurError" }); }  // blurred before its first frame is shown or sent
  return track;
}
