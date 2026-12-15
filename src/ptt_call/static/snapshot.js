// Snapshot (ADR 0063): a picture of what the spotlight shows, kept in the meeting's own folder on the server.
import { $, me, send } from "./state.js";
import { t } from "./i18n.js";

const W = 1280, H = 720;
const button = $("snapshot");

function paintCard(g, tile) {  // no camera: the card as it looks, the initial on the person's colour
  const hue = tile.style.getPropertyValue("--hue") || 215, avatar = tile.querySelector(".avatar");
  const back = g.createLinearGradient(0, 0, W, H);
  back.addColorStop(0, `hsl(${hue} 60% 90%)`); back.addColorStop(1, `hsl(${hue} 50% 78%)`);
  g.fillStyle = back; g.fillRect(0, 0, W, H);
  g.fillStyle = getComputedStyle(avatar).backgroundColor;
  g.beginPath(); g.arc(W / 2, H / 2, 160, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#fff"; g.font = "600 150px Poppins, system-ui, sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
  g.fillText(avatar.textContent, W / 2, H / 2 + 8);
}

function paintVideo(g, video) {  // like the panel shows it: the picture covers the frame
  const scale = Math.max(W / video.videoWidth, H / video.videoHeight), w = video.videoWidth * scale, h = video.videoHeight * scale;
  g.drawImage(video, (W - w) / 2, (H - h) / 2, w, h);
}

function frame(tile) {
  const canvas = document.createElement("canvas"), video = tile.querySelector("video.cam");
  canvas.width = W; canvas.height = H;
  if (video?.videoWidth) paintVideo(canvas.getContext("2d"), video); else paintCard(canvas.getContext("2d"), tile);
  return canvas;
}

button.onclick = () => {
  const tile = document.querySelector(".tile.spot");
  if (tile) send("snapshot", { image: frame(tile).toDataURL("image/jpeg", 0.9).split(",")[1], target: tile.dataset.user });  // the base64 part only
};

const box = $("toast");
let hide = 0;

export function say(text) {  // a message everybody sees for a few seconds, over the call
  box.textContent = text; box.hidden = false;
  clearTimeout(hide);
  hide = setTimeout(() => { box.hidden = true; }, 5000);
}

function words(m) {  // who took it and of whom: the person in the spotlight is told too
  if (!m.name) return t("snapshot.failed");
  if (m.user === me()) return m.of ? t("snapshot.mine", { of: m.of }) : t("snapshot.mineAny");
  if (!m.of) return t("snapshot.any", { name: m.user });
  return m.of === me() ? t("snapshot.ofYou", { name: m.user }) : t("snapshot.other", { name: m.user, of: m.of });
}

export const gotSnapshot = (m) => say(words(m));  // the server sends it to everybody when it was saved, only to the sender when it was refused
