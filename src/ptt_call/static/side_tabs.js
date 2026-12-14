// The tabs of the right panel on wide screens (ADR 0074): the queue with the moderator tools, the notes, and the rules.
const tabs = [...document.querySelectorAll(".side-tab")];

function choose(name) {
  document.body.dataset.sideTab = name;
  tabs.forEach((tab) => tab.setAttribute("aria-selected", String(tab.dataset.side === name)));
}

tabs.forEach((tab) => { tab.onclick = () => choose(tab.dataset.side); });
choose("queue");
