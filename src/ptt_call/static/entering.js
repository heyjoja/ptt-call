// Entering a meeting: the radio sound loads behind animation/loading.html, which always finishes a full turn before the
// meeting is shown, so the screen never flashes and the animation is never cut (ADR 0036). Nothing here can keep a
// person out: every failure just lifts the screen.
import { $ } from "./state.js";
import { loadSound } from "./sound.js";

const MAX_MS = 15000;  // whatever goes wrong, the screen lifts after this long
const ANIMATION_START_MS = 4000;  // a frame that fails to load tells nobody: give the animation up after this long
let current = null;

const wantsAnimation = () =>
  document.querySelector('meta[name="ptt-loading"]')?.content === "on"
  && !matchMedia("(prefers-reduced-motion: reduce)").matches  // movement is not forced on anybody
  && !document.documentElement.dataset.lite;  // and the 267 KB file is not worth a slow or metered link

export function startEntering() {
  if (current) return current;  // a retry of the same entry keeps the one screen
  const screen = $("entering"), frame = $("entering-frame"), app = document.querySelector(".app");
  const now = { connected: false, sound: false, turns: 0, animated: wantsAnimation(), hooked: false };
  const safety = setTimeout(() => finish(), MAX_MS);
  const finish = () => {
    clearTimeout(safety);
    screen.hidden = true;
    app.inert = false;
    frame.removeAttribute("src");
    current = null;
  };
  // Ready to lift: in. With an animation running it is lifted only where a turn ends, never in the middle of one.
  const tryFinish = (atTurnEnd = false) => {
    const ready = now.connected && now.sound && (!now.animated || now.turns >= 1);
    if (ready && (atTurnEnd || !now.animated)) finish();
  };
  const giveUpAnimation = () => { now.animated = false; now.hooked = true; tryFinish(); };
  loadSound().then(() => { now.sound = true; tryFinish(); });
  if (now.animated) {
    screen.hidden = false;
    app.inert = true;  // nothing can be pressed behind it
    frame.onload = () => hook(frame, now, tryFinish, giveUpAnimation);
    frame.src = "/animation/loading.html";
    setTimeout(() => { if (!now.hooked) giveUpAnimation(); }, ANIMATION_START_MS);
  }
  return (current = { connected: () => { now.connected = true; tryFinish(); }, abort: finish });
}

// Lottie tells us when a turn of the animation ends; if the file is not what we expect, we just stop waiting for it.
function hook(frame, now, tryFinish, giveUp) {
  const anim = frame.contentWindow?.anim;
  if (!anim?.addEventListener) return giveUp();
  now.hooked = true;
  anim.goToAndPlay(0, true);  // the person sees a whole turn, from its first frame
  anim.addEventListener("loopComplete", () => { now.turns += 1; tryFinish(true); });
}

export const enteredMeeting = () => current?.connected();
export const stopEntering = () => current?.abort();
