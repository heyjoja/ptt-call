# 0039 — A floating button bar with no box, and a side panel that can be hidden

- Status: accepted
- Date: 2026-12-12

## Context
ADR 0038 made the button bar a fixed strip below the scrolling part. In use it behaved like a panel with a background: people in the list disappeared behind that strip and the bar felt like a separate block. The person wants the bar fixed at the bottom centre of the screen, with nothing behind it, and everything else happening above and behind it. They also want to hide the right panel to give the middle more room.

## Decision
- `.controls` floats (`position: absolute` inside the middle panel; `fixed` on a phone) at the bottom centre, with no background, shadow or padding; only the buttons take clicks. Because it is placed in the middle panel, it stays centred when that panel grows.
- The scrolling part runs behind the bar. Its bottom padding is the bar's height (`--bar-h`, measured by a `ResizeObserver` in `bar.js`), so the last person can always be scrolled above the buttons. On a phone a free strip under the page keeps the same promise.
- The close button (`#side-toggle`) sits in the top-right corner of the right panel itself, so nobody crosses the screen to close it. Once the panel is hidden, its twin (`#side-open`) sits in the same corner of the middle panel to open it again. Both are hidden on a phone and in the lobby; hiding is `body[data-side="closed"]`; labels come from the messages (`side.hide`, `side.show`).

## Consequences
- Supersedes the "bar below the scroll box" part of ADR 0038 (one vertical scroll, no inner scrollers stay).
- The choice of hidden panel is not saved between visits (not needed yet).

## Links
- Related: ADR 0023 (phone layout), 0029, 0038
