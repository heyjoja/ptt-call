# 0064 - Our own tooltips

- Status: accepted
- Date: 2026-12-13

## Context
José: the button tooltips (the `title` attribute, ADR 0063 follow-up) do not appear. The browser's bubble is slow, tiny and does not show on some screens or while the page is busy under the pointer.

## Decision
- `tooltips.js` shows a bubble of ours (`#tip`) with the element's `title` text when the mouse is over it or when it gets keyboard focus. While it is shown the title is lent to `data-tip` so the browser's own bubble does not appear too, and it is given back when the bubble hides. Every button keeps its `title` (and its message in `lang_*.js`), so the words stay translated and screen readers keep their names.
- The bubble sits above the element (below if the window top is too close), stays inside the window, and hides on press, scroll, leaving, or when the element is redrawn.
- Touch screens have no hover: they get no bubble (a long press would collide with hold-to-talk).

## Consequences
A phone user still cannot read a tooltip; the icons rely on their shapes there. Tests that read a button's `title` while the mouse is over it would see it missing.
