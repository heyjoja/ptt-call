// Entering a meeting: for 4 seconds the screen says a phrase in an announce pill (ADR 0126) while the connection and the
// Aura sound load behind it, so the person never sees the page half built. Nothing here can keep a person out: every
// failure just lifts the screen.
import { $ } from "./state.js";
import { loadSound } from "./sound.js";
import { nextPhrase } from "./phrases.js";

const MAX_MS = 15000;  // whatever goes wrong, the screen lifts after this long
const SHOW_MS = 4000;  // the screen always stays this long, so there is time to read
const SWAP_MS = 1350;  // a new phrase about three times in those four seconds
let current = null;

const wantsScreen = () =>
  document.querySelector('meta[name="ptt-loading"]')?.content === "on"
  && !matchMedia("(prefers-reduced-motion: reduce)").matches  // movement is not forced on anybody
  && !document.documentElement.dataset.lite;  // nor a wait on a slow or metered link

function say() {
  const node = $("entering-phrase");
  node.textContent = nextPhrase();
  node.classList.remove("anp-swap");
  void node.offsetWidth;  // restarts the fade
  node.classList.add("anp-swap");
}

export function startEntering() {
  if (current) return current;  // a retry of the same entry keeps the one screen
  const screen = $("entering"), app = document.querySelector(".app");
  const shown = wantsScreen();
  const now = { connected: false, sound: false, waited: !shown };
  const timers = [setTimeout(() => finish(), MAX_MS)];
  const finish = () => {
    timers.forEach(clearTimeout);  // also stops the interval
    screen.hidden = true;
    app.inert = false;
    current = null;
  };
  const tryFinish = () => { if (now.connected && now.sound && now.waited) finish(); };
  loadSound().then(() => { now.sound = true; tryFinish(); });
  if (shown) {
    screen.hidden = false;
    app.inert = true;  // nothing can be pressed behind it
    say();
    timers.push(setInterval(say, SWAP_MS), setTimeout(() => { now.waited = true; tryFinish(); }, SHOW_MS));
  }
  return (current = { connected: () => { now.connected = true; tryFinish(); }, abort: finish });
}

export const enteredMeeting = () => current?.connected();
export const stopEntering = () => current?.abort();
