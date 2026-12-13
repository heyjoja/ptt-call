// The page speaks the language of the person's browser (Spanish or English) and they can change it at any time (ADR 0035).
import { en } from "./lang_en.js";
import { es } from "./lang_es.js";

const MESSAGES = { en, es };
const KEY = "ptt-lang";
const listeners = [];

const remembered = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
const remember = (code) => { try { localStorage.setItem(KEY, code); } catch { /* storage blocked: it is asked again next time */ } };
const known = (tag) => { const code = String(tag || "").slice(0, 2).toLowerCase(); return code in MESSAGES ? code : null; };

// The address wins (and is remembered), then the person's last choice, then the first browser language we speak.
function detect() {
  const asked = known(new URLSearchParams(location.search).get("lang"));
  if (asked) { remember(asked); return asked; }
  const browser = navigator.languages?.length ? navigator.languages : [navigator.language];
  return known(remembered()) || browser.map(known).find(Boolean) || "en";
}

let current = detect();
export const lang = () => current;

export function t(key, values = {}) {
  const text = MESSAGES[current][key] ?? MESSAGES.en[key] ?? key;
  return text.replace(/\{(\w+)\}/g, (_, name) => values[name] ?? "");
}

// Fixed text in the page: a data-i18n attribute names its message; data-i18n-attr lists attribute:message pairs.
export function applyStatic() {
  document.documentElement.lang = current;
  document.querySelectorAll("[data-i18n]").forEach((node) => { node.textContent = t(node.dataset.i18n); });
  document.querySelectorAll("[data-i18n-attr]").forEach((node) => {
    node.dataset.i18nAttr.split(",").forEach((pair) => { const [attr, key] = pair.split(":"); node.setAttribute(attr, t(key)); });
  });
}

// Text a module builds itself is redrawn through a listener when the language changes.
export const onLanguage = (listener) => { listeners.push(listener); };

export function setLang(code) {
  if (!known(code) || code === current) return;
  current = code;
  remember(code);
  applyStatic();
  listeners.forEach((listener) => listener());
}

applyStatic();
