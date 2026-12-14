// The title and the agenda of the meeting (ADR 0080), both optional: the title goes in the header and in the browser tab ("Aura | Daily"),
// the agenda is a list in the right panel, with its own tab only when there is one.
import { $, el } from "./state.js";
import { t } from "./i18n.js";

const tab = $("agenda-tab");

export function renderAbout(m) {
  const title = m.title || "";
  $("meeting-title").textContent = title ? `| ${title}` : "";
  $("meeting-title").hidden = !title;
  document.title = title ? `${t("top.title")} | ${title}` : t("top.title");
  const topics = m.agenda || [];
  $("agenda-list").replaceChildren(...topics.map((topic) => el("li", topic)));
  tab.hidden = topics.length === 0;
  if (tab.hidden && document.body.dataset.sideTab === "agenda") $("side-tabs").querySelector('[data-side="queue"]').click();  // nothing to show there
}

export function clearAbout() {  // out of the meeting: the tab is just "Aura" again, and nothing of its agenda stays
  document.title = t("top.title");
  $("meeting-title").hidden = true;
  $("agenda-list").replaceChildren();
  tab.hidden = true;
  if (document.body.dataset.sideTab === "agenda") $("side-tabs").querySelector('[data-side="queue"]').click();
}
