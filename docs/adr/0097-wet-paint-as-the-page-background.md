# 0097 - The wet paint becomes the background of the whole page

- Status: accepted
- Date: 2026-12-15

## Context
After ADR 0094 to 0096 the paint filled only the main panel, with the two side panels in a separate static navy-to-blue gradient. In José's `error2.png` the three surfaces did not read as one design. He decided the paint should be the background of the whole system, and asked to do it in steps: first move the paint, then (a later step) bring the rest of the design into line with it.

## Decision
- **The paint's box moves from the main panel to the page** (`paint.js` puts it first in `<body>`, `position: fixed; inset: 0; z-index: -1`), so it runs behind the left rail, the main panel, the right panel and the lobby. The pointer twists it anywhere on the page. The page's old pale blue-grey stays behind it as `html`'s colour.
- **The main panel is transparent on a computer** so the page's paint shows through it; the spotlight card is transparent too and the stage under it is hidden, as in ADR 0094.
- **Unchanged for now:** the two side panels keep their own navy-to-blue gradient (ADR 0096) and sit over the paint; the glass chips for the title and the stage words stay (ADR 0095). Making the panels glass over the paint is the next step.
- The paint is no longer hidden when the whiteboard is on (it is behind everything; the board has its own surface). On a phone (up to 760 px) it is still not drawn.

## Consequences
- The main panel no longer has an edge of its own: its shape shows only through the things on it, and the clock tab cut into its corner (drawn in the page's pale colour) now looks like a pale notch on the paint.
- The lobby (create or join a meeting) also sits on the paint, with its white card on top.
- One full-viewport WebGL loop runs for the whole session on a computer, a larger area than before; the cap of 30 frames a second and the pause when hidden stay, and the cost was not measured.
- Checked in Chrome (software WebGL): the lobby, the classic call and two people in the spotlight, with the canvas running and no page errors. Not checked: the whiteboard, a poll or a shared screen over the page paint, a real GPU, other browsers, or the E2E tests.
