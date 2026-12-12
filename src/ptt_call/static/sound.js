// The radio click that plays when someone enters the meeting (ADR 0022): Opus (~1 KB), or MP3 where Opus is missing.
const audio = new Audio();
audio.preload = "auto";
audio.src = audio.canPlayType('audio/ogg; codecs="opus"') ? "/static/sound/radio.ogg" : "/static/sound/radio.mp3";

export function playJoin() {
  audio.currentTime = 0;
  audio.play().catch(() => {});  // the browser may refuse before the first tap; the sound is a nicety
}
