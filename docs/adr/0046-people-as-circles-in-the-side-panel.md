# 0046 - People as name circles in the side panel; speaker strip over the board

- Status: accepted (shown only when a moderator turns the board on: ADR 0047)
- Date: 2026-12-13

## Context
The middle of the page becomes the whiteboard (ADR 0044), so the participants' tiles no longer fit there.

## Decision
- The participants move to the right panel as small round avatars (the initials circle with the speaking pulse of ADR
  0037, the role star and the raised hand), in a wrapping row so many fit. Every circle keeps its plain-text label for
  screen readers and tests. A moderator's actions for a person open from their circle.
- The big stage avatar is replaced by a compact strip over the board: who has the floor, the timer and the
  "tap to enable sound" button. The floor queue and the rules stay in the right panel.
- On a phone a Board tab joins Meeting / Queue / Rules, so drawing does not fight with scrolling.

## Consequences
Supersedes the tile layout of ADR 0020 and ADR 0043 and the centre of ADR 0038. Existing E2E flows that read the
tiles or the stage avatar are adapted.

## Links
- Related: ADR 0044, 0037, 0039.
