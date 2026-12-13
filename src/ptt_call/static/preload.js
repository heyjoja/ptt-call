// On a very slow connection, download everything a call needs first, with a progress bar, and only then let the
// person start the call: the link does one thing at a time instead of two (ADR 0031).
import { $ } from "./state.js";
import { onLanguage, t } from "./i18n.js";

const SLOW_START_MS = 2500;  // the page itself took this long to arrive: the link is slow, whatever it claims to be
const link = navigator.connection || {};
const slow = new URLSearchParams(location.search).has("slow") || link.saveData
  || /^(slow-2g|2g|3g)$/.test(link.effectiveType || "") || performance.now() > SLOW_START_MS;

const lock = (on) => document.querySelectorAll(".mode-choose, .mode-create").forEach((part) => { part.inert = on; });
let saying = "loading.slow", counted = null;  // the message and the progress now on screen, so a change of language can redraw them
const paint = () => {
  $("loading-text").textContent = t(saying);
  $("loading-detail").textContent = counted ? t("loading.kb", counted) : t("loading.starting");
};
const say = (key) => { saying = key; paint(); };

function show(done, total, wire) {  // the bar counts unpacked bytes; the words say what actually travels
  $("loading-bar").value = Math.min(100, Math.round((100 * done) / total));
  counted = { done: Math.round((done * wire) / 1024), total: Math.round((total * wire) / 1024) };
  paint();
}

async function pull(file, before, total, wire) {
  const response = await fetch(file.url);  // lands in the browser's cache: the call finds it there
  if (!response.ok) throw new Error(file.url);
  if (!response.body) return before + (await response.arrayBuffer()).byteLength;
  const reader = response.body.getReader();
  let got = 0;
  for (let part = await reader.read(); !part.done; part = await reader.read()) {
    got += part.value.length;
    show(before + got, total, wire);
  }
  return before + got;
}

async function download() {
  const opus = new Audio().canPlayType('audio/ogg; codecs="opus"') !== "";
  const { files } = await (await fetch("/preload.json", { cache: "no-store" })).json();
  const needed = files.filter((file) => file.url.endsWith(".mp3") !== opus);  // one of the two join sounds
  const total = needed.reduce((sum, file) => sum + file.bytes, 0);
  const wire = needed.reduce((sum, file) => sum + file.packed, 0) / total;  // packed bytes per unpacked byte
  let done = 0;
  for (const file of needed) done = await pull(file, done, total, wire);  // one after another: one thing at a time
}

async function run() {
  document.body.dataset.loading = "1";
  $("loading").hidden = false;
  $("loading-retry").hidden = true;
  counted = null;
  say("loading.slow");
  $("loading-bar").value = 0;
  lock(true);
  try {
    await download();
    $("loading").hidden = true;
  } catch {
    say("loading.failed");
    $("loading-retry").hidden = false;
  }
  lock(false);
  delete document.body.dataset.loading;
}

$("loading-retry").onclick = run;
onLanguage(paint);
// Resolves when the tools are in (at once on a good link, and also after a failed try so nobody is locked out).
export const ready = slow ? run() : Promise.resolve();
