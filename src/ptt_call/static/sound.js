// The radio click that plays when someone enters the meeting (ADR 0022): Opus (~1 KB), or MP3 where Opus is missing.
// It is loaded when somebody enters a meeting, not when the page opens (ADR 0036).
const LOAD_LIMIT_MS = 6000;  // some phones never preload: do not keep the person waiting for a promise that will not come
let audio = null, loading = null;

export function loadSound() {
  loading ||= new Promise((resolve) => {
    audio = new Audio();
    audio.preload = "auto";
    ["canplaythrough", "loadeddata", "error"].forEach((type) => audio.addEventListener(type, resolve, { once: true }));
    setTimeout(resolve, LOAD_LIMIT_MS);
    audio.src = audio.canPlayType('audio/ogg; codecs="opus"') ? "/static/sound/radio.ogg" : "/static/sound/radio.mp3";
    audio.load();
  });
  return loading;
}

export async function playJoin() {
  await loadSound();
  audio.currentTime = 0;
  audio.play().catch(() => {});  // the browser may refuse before the first tap; the sound is a nicety
}
