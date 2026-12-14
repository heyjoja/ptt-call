// Tooltips (ADR 0064): the browser's own `title` bubble is slow, tiny and sometimes never appears, so a bubble of ours shows
// the same text on mouse hover and on keyboard focus. While it is shown the title is lent to `data-tip`, so there is no double bubble.
const tip = Object.assign(document.createElement("div"), { id: "tip", hidden: true });
tip.setAttribute("role", "tooltip");
document.body.append(tip);
let shown = null;

function hide() {
  if (!shown) return;
  if (shown.dataset.tip) { shown.title = shown.dataset.tip; delete shown.dataset.tip; }  // the title goes back where it was
  tip.hidden = true;
  shown = null;
}

function place(target) {  // above the button, or below it when the top of the window is too close; never outside the window
  const r = target.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.left = `${Math.min(Math.max(8, r.left + r.width / 2 - w / 2), innerWidth - w - 8)}px`;
  tip.style.top = `${r.top - h - 8 >= 4 ? r.top - h - 8 : r.bottom + 8}px`;
}

function show(target) {
  hide();
  const text = target.title;
  if (!text) return;
  target.dataset.tip = text;
  target.removeAttribute("title");
  tip.textContent = text;
  tip.hidden = false;
  shown = target;
  place(target);
}

const titled = (event) => event.target.closest?.("[title]");
document.addEventListener("pointerover", (event) => {
  const target = event.pointerType === "mouse" && titled(event);
  if (target && target !== shown) show(target);
});
document.addEventListener("pointerout", (event) => { if (shown && !shown.contains(event.relatedTarget)) hide(); });
document.addEventListener("focusin", (event) => { const target = titled(event); if (target?.matches(":focus-visible")) show(target); });
document.addEventListener("focusout", hide);
document.addEventListener("pointerdown", hide);
addEventListener("scroll", hide, true);
setInterval(() => { if (shown && !shown.isConnected) hide(); }, 500);  // the tile was redrawn under the pointer
