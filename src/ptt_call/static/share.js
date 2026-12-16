// Screen sharing (ADR 0069): the same permission as the camera (ADR 0061), its own button, and the shared screen replaces the
// person's picture in their tile, as the camera does. Only the picture changes; the sound is never shared from here.
import { $, me, state } from "./state.js";
import { t } from "./i18n.js";
import { renderRoster } from "./roster.js";
import { renderBoardMode } from "./board_mode.js";
import { setTab } from "./tabs.js";

const screens = new Map();  // person -> their shared screen (<video>) for their tile
const tracks = new Map();  // person -> the screen track, to show it big as well
const view = $("screen-view");
let room = null, on = false;
const button = $("share-screen");

export const screenOf = (user) => screens.get(user);

let big = null;  // the element showing the latest screen big, and its track

function showBig() {  // the latest screen fills the main panel, or half of it beside the whiteboard (ADR 0071)
  const user = [...state.sharing].pop(), was = document.body.dataset.screen === "on";
  big?.track.detach(big.el);
  big = null;
  view.replaceChildren();
  document.body.dataset.screen = user ? "on" : "off";
  if (!user) { if (was && document.body.dataset.tab === "screen") setTab(document.body.dataset.board === "on" ? "board" : "meeting"); return; }
  const el = tracks.get(user).attach();
  el.muted = true;
  big = { el, track: tracks.get(user) };
  view.append(Object.assign(document.createElement("span"), { className: "screen-name", textContent: t("screen.of", { name: user }) }), el);
  if (!was) setTab("screen");  // a phone opens on the screen, as it does on the board
}

function setScreen(user, track) {
  screens.get(user)?.remove();
  tracks.delete(user);
  state.sharing.delete(user);
  if (track) {
    tracks.set(user, track);
    const el = track.attach();
    el.muted = true;  // a screen's sound is not part of the call (ADR 0069)
    el.className = user === me() ? "cam screen mine" : "cam screen";
    screens.set(user, el);
    state.sharing.add(user);
  } else screens.delete(user);
  showBig();
  if (state.last) { renderBoardMode(state.last); renderRoster(state.last); }  // the people move to the right panel while a screen is shared (ADR 0107)
}

function paint() {
  button.setAttribute("aria-pressed", String(on));
  const words = t(on ? "share.screen.off" : "share.screen.on");
  button.title = words; button.setAttribute("aria-label", words);
}

async function toggle() {
  try { await room.localParticipant.setScreenShareEnabled(!on); on = !on; }
  catch { $("status").textContent = t("share.screen.denied"); }  // the browser's picker was cancelled, or refused
  if (!on) setScreen(me(), null);
  paint();
}

export function watchScreens(connected, RoomEvent) {
  room = connected;
  button.hidden = false;
  button.onclick = toggle;
  const isScreen = (publication) => publication.source === "screen_share";
  room.on(RoomEvent.TrackSubscribed, (track, publication, who) => { if (isScreen(publication)) setScreen(who.identity, track); });
  room.on(RoomEvent.TrackUnsubscribed, (track, publication, who) => { if (isScreen(publication)) setScreen(who.identity, null); });
  room.on(RoomEvent.LocalTrackPublished, (publication) => { if (isScreen(publication)) setScreen(me(), publication.track); });
  room.on(RoomEvent.LocalTrackUnpublished, (publication) => { if (isScreen(publication)) { on = false; setScreen(me(), null); paint(); } });  // the browser's own "stop sharing" also ends it here
  room.on(RoomEvent.Disconnected, () => { button.hidden = true; on = false; screens.clear(); tracks.clear(); state.sharing.clear(); showBig(); paint(); });
  paint();
}
