# 0029 — The page fits the window at any zoom

- Status: accepted
- Date: 2026-12-12

## Context
Zooming the browser in shrinks the window in CSS pixels (200% on a 1280x800 window is a 640x400 window). The page
then needed a long page scroll: the talk button, the roster and the side panel ended up far below the fold.

## Decision
- The page is exactly the window (`html, body { overflow: hidden }`, `.app { height: 100dvh }`) and never scrolls.
  Only inner panels scroll: the main panel, the side panel and the stage when its content does not fit.
- Sizes follow the window height with `clamp()` (stage, big avatar, buttons, spacing), so the stage shrinks before
  anything is pushed out.
- The talk controls are `position: sticky` at the bottom of the main panel, so they stay in view while it scrolls
  (they are `fixed` on phones, ADR 0023).
- Three layouts by width: three columns above 1180 px; logo bar on top with the side panel beside from 761 to 1180;
  tabs and a fixed talk bar up to 760 px (this used to start at 640 px, so zoomed-in desktops get the tabbed layout).
- `compact.css` trims decoration in short windows (height up to 640 px: smaller header and tiles, no stage hint or
  "Speaking" pill; up to 480 px: no big avatar, End meeting on the talk row).
- Panels are `position: relative`: the roster's `sr-only` labels were absolutely positioned against the window and
  escaped the clipping, which showed up as phantom page height.

## Revision (ADR 0038)
The inner scroll boxes of the stage and the participant list, and the sticky bar, were replaced by one vertical scroll
for the whole centre with the button bar outside it.

## Consequences
- At extreme zoom (400%, 320x200) the main panel scrolls inside itself; the page does not.
- The tabbed layout now appears up to 760 px wide, not 640 px.
- One E2E test per window size stands for a zoom level; real browser zoom (Ctrl +) and browser chrome (address bar
  height on phones) were not tried by hand.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Let the page scroll (status quo) | Pushes the talk button out of reach when zoomed |
| Scale everything with `zoom` or `transform` | Blurs text and fights the browser's own zoom |
| One tabbed layout at every width | Wastes space on a normal desktop window |

## Links
- Related: ADR 0020, ADR 0023
