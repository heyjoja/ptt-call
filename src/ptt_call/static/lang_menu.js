// The language menu in the left bar: it shows the language in use, picked from the browser, and changes it on a click (ADR 0035).
import { $ } from "./state.js";
import { lang, onLanguage, setLang } from "./i18n.js";

const menu = $("lang-menu"), button = $("lang-button");

function paint() {
  $("lang-code").textContent = lang().toUpperCase();
  menu.querySelectorAll("[data-lang]").forEach((item) => item.setAttribute("aria-checked", String(item.dataset.lang === lang())));
}

function toggle(open) {
  menu.hidden = !open;
  button.setAttribute("aria-expanded", String(open));
}

button.onclick = () => toggle(menu.hidden);
menu.onclick = (event) => {
  const item = event.target.closest("[data-lang]");
  if (!item) return;
  setLang(item.dataset.lang);
  toggle(false);
  button.focus();
};
document.addEventListener("click", (event) => { if (!event.target.closest(".lang")) toggle(false); });
document.addEventListener("keydown", (event) => { if (event.key === "Escape" && !menu.hidden) { toggle(false); button.focus(); } });
onLanguage(paint);
paint();
