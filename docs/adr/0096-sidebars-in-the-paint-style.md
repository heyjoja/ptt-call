# 0096 - The two side panels in the main panel's style: navy to blue, with glass on top

- Status: deprecated (superseded by ADR 0098: the sidebars are now frosted glass over the page's paint)
- Date: 2026-12-15

## Context
After the wet paint (ADR 0092, 0095) the main panel is deep navy to blue, while the left rail and the right panel were still pale and flat. José asked that both sidebars take similar colours and one common style (his `app.png`).

## Decision
- **Both side panels get the paint's colours as a still gradient**, navy at the top to blue at the bottom (`#0a1a3c`, `#1b44a6`, `#2f6bff`), with a thin light edge. It is a plain CSS gradient, not a second or third WebGL canvas, so it costs nothing at run time.
- **Light words where they sit straight on the panel** (the queue title and its hint, the notes' "Saved" line); **glass cards** for what sits on it (queue, moderator tools, rules, agenda, person card), with a blur and a light edge like the button bar, keeping dark words inside them. The tabs, the panel's toggle and the notes editor stay white.
- **The left rail:** the language button becomes glass with light words; the logo sits on a white disc because it was drawn to be multiplied over a light panel and vanished on navy (its multiply blend is switched off there).
- **Computers only** (from 761 px, like the paint): a phone keeps its pale panels.

## Consequences
- The three panels now read as one family; the page's pale blue-grey shows only in the gaps between them.
- The gradient is fixed: the sidebars do not move with the paint, so their colours do not match the paint at every moment.
- Anything inside the right panel that was not seen (a poll's panel, the person card of a clicked circle, an agenda) was restyled by the same card rules but not looked at on the dark panel.
- Checked in Chrome at 1500 px: the queue, notes and rules tabs and the left rail, no page errors. Not checked: the poll, the agenda, a clicked person's card, the sidebars with the whiteboard on, other browsers, or the E2E tests.
