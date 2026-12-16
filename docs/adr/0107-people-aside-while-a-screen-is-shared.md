# 0107 - While a screen is shared, the people move to the right panel as circles, as with the whiteboard

- Status: accepted
- Date: 2026-12-15

## Context
With the whiteboard on, the people leave the call area and sit in the right panel as small circles (ADR 0047). With a shared screen, they stayed over the screen at the bottom of the main panel, on a dark strip. José asked that, while a screen is shared, the people go to the right panel the same way as with the whiteboard.

## Decision
- One rule decides where the people are: **aside** when the whiteboard is on or a screen is shared (`aside(m)` in `board_mode.js`). In aside, the people are circles in the right panel, above the tabs, with their actions in the person card, as on the whiteboard.
- The page marks it with `<body data-people="aside|stage">`. The whiteboard attribute (`data-board`) keeps its own meaning (the board is shown); the circle styles in `board.css` and the ring rules in `ring_avatar.css` now follow `data-people`, so they apply in both cases.
- Spotlight and the per-person actions are off in aside, as on the whiteboard. When the screen stops, the people go back to the call area.
- Computers only: a phone keeps its own layout (its tab for the screen is unchanged).

## Consequences
- The screen fills the main panel without the people over it; the dark strip at its bottom now holds only the talk buttons.
- A person who shares a screen also appears as a circle showing that screen (as their camera would), which is the existing behaviour of their tile.
- Checked in Chrome with three people: with the screen shared, the right panel shows the circles and the main panel only the screen; after stopping, the people are back in the call area; no page errors. Not checked: the screen together with the whiteboard (its layout with the split), a phone, or other browsers.
