// The tab bar of the phone layout (ADR 0023): meeting, floor queue and rules; on wide screens CSS hides it.
const tabs = [...document.querySelectorAll(".tab")];

export function setTab(name) {
  document.body.dataset.tab = name;
  tabs.forEach((tab) => tab.setAttribute("aria-selected", String(tab.dataset.tab === name)));
}

tabs.forEach((tab) => { tab.onclick = () => setTab(tab.dataset.tab); });
setTab("meeting");
