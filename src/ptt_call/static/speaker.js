// On a phone the sound can come out of the loudspeaker or of the earpiece, and some phones only ever use one: the person
// can choose where it goes (ADR 0036). The browser may not allow it, and then the page says so instead of doing nothing.
import { $ } from "./state.js";
import { onLanguage, t } from "./i18n.js";

const KEY = "ptt-speaker";
const LOUD = /speaker|altavoz|loud|hands.?free|manos libres/i;
const EAR = /earpiece|receiver|handset|auricular/i;
const button = $("speaker");

export const onPhone = () => (navigator.userAgentData?.mobile ?? /Android.+Mobile|iPhone|iPod/i.test(navigator.userAgent)) && matchMedia("(pointer: coarse)").matches;
const saved = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
let loud = saved() !== "ear";  // a walkie-talkie is heard aloud unless the person says otherwise

const canChoose = () => typeof HTMLMediaElement.prototype.setSinkId === "function";

async function wanted() {  // the output device for the chosen mode, if the browser lists one
  try {
    const outputs = (await navigator.mediaDevices.enumerateDevices()).filter((device) => device.kind === "audiooutput");
    const [yes, no] = loud ? [LOUD, EAR] : [EAR, LOUD];
    return outputs.find((device) => yes.test(device.label) && !no.test(device.label));
  } catch { return undefined; }
}

export async function route(element) {  // true when this voice now goes where the person chose
  if (!onPhone() || !canChoose()) return false;
  const device = await wanted();
  if (!device) return false;
  try { await element.setSinkId(device.deviceId); return true; } catch { return false; }
}

function paint() {
  button.dataset.mode = loud ? "loud" : "ear";
  const label = t(loud ? "speaker.toEar" : "speaker.toLoud");  // what a tap will do
  button.title = label;
  button.setAttribute("aria-label", label);
}

async function choose() {
  loud = !loud;
  try { localStorage.setItem(KEY, loud ? "loud" : "ear"); } catch { /* storage blocked */ }
  paint();
  const voices = [...document.querySelectorAll("audio[data-speaker]")];
  const moved = (await Promise.all(voices.map(route))).some(Boolean);
  if (moved || (canChoose() && (await wanted()))) return;
  const picker = (voices[0] || new Audio()).webkitShowPlaybackTargetPicker;  // Safari: the system's own route menu
  if (picker) return picker.call(voices[0] || new Audio());
  $("status").textContent = t("speaker.unsupported");
}

button.hidden = !onPhone();
button.onclick = choose;
onLanguage(paint);
paint();
window.pttSpeaker = { route };  // test seam
