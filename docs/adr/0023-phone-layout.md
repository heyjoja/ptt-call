# 0023 — Phone layout: floating talk bar and tabs

- Status: accepted
- Date: 2026-12-12

## Context
On a phone the redesigned meeting page (ADR 0020) was a long scroll: the talk button sat below the roster and the
queue and rules were far down, so the main action was often off screen and the header took a lot of height.

## Decision
- The talk bar (`.controls`) is `position: fixed` at the bottom on screens up to 640 px, respecting the safe area
  (`viewport-fit=cover`); the page gets bottom padding so nothing hides behind it.
- A tab bar (Meeting / Floor queue / Rules, `tabs.js`) swaps the sections; the bar follows to every tab. The Floor
  queue tab shows the number of people waiting. On wide screens CSS hides the tabs and shows everything.
- The header is one row (Live chip + Share); the title and date leave it and the date moves onto the stage.
- The "or hold Space" hint is dropped on coarse pointers (no keyboard on a phone).
- All of it is CSS (`mobile.css`) plus a tiny module; element ids and list labels are unchanged.

## Consequences
- The most used control is always reachable with a thumb. Five E2E flows guard it (iPhone 13 profile), and mutating
  `position: fixed` or the tab rules makes them fail.
- Not checked on a real phone yet (only Chrome device emulation).

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Separate mobile page | Two pages to keep in sync for one layout change |
| Sticky (not fixed) bar | Needs a scroll container; fixed is simpler and tested |
