// A different phrase for the entering screen each time, never the same one twice in a row (ADR 0126).
import { lang } from "./i18n.js";
import * as en from "./phrases_en.js";
import * as es from "./phrases_es.js";

const WORDS = { en, es };
const pick = (list) => list[Math.floor(Math.random() * list.length)];

let last = "";
export function nextPhrase() {
  const { templates, things } = WORDS[lang()] ?? en;
  let phrase = last;
  while (phrase === last) phrase = pick(templates).replace("{x}", pick(things));
  return (last = phrase);
}
