# 0118 - In the start form, the title stays and the form scrolls

- Status: accepted
- Date: 2026-12-15

## Context
In the start form the whole main panel scrolled, so on a short window the "Aura" header and the title "Crea o únete a una reunión" scrolled away with the fields. José asked that they stay fixed and that only the form scrolls.

## Decision
- The fields, the device check, the code field, the buttons and the create form's parts are wrapped in one `<div class="lobby-form">` (the title, the hint and the loading line stay outside it).
- In the lobby the main panel no longer scrolls; the lobby is a column that fills the panel, with the title and hint fixed at the top and the form taking the rest and scrolling on its own, with a thin light scrollbar. The "Aura" header stays because it sits outside the scrolling part.
- The one selector that named the name field as a direct child of the lobby (`#lobby > label`) now names it inside the wrapper.
- Computers only (from 761 px), with the Lull style of ADR 0117; the phone keeps its page scroll.

## Consequences
- The form is top-aligned under the title instead of centred in the panel; on a tall window there is empty space below it.
- Checked in Chrome at 1300 by 620 px with the create form open: the main panel did not scroll, the title stayed at the same place (80 px from the top) while the form scrolled to its last button, and there were no page errors. Not checked: a window tall enough to need no scroll (visual centring), the phone, the join flow end to end after the new wrapper, other browsers, or the E2E tests that read the lobby's structure.
