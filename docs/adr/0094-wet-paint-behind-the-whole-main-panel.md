# 0094 - The wet paint behind the whole main panel, not only inside the spotlight card

- Status: accepted
- Date: 2026-12-15

## Context
ADR 0092 drew the wet paint inside the spotlight card, which exists only when exactly two people are in a call; ADR 0093 widened that to "alone with Aimee while she answers". José kept seeing the old flat background: in his captures the main panel was the classic view (himself and Aimee on standby), and "the spotlight" for him is that big central surface. Aimee is in the call only while she answers (ADR 0067, rule 1), so no variant of the spotlight rule would have shown the paint where he looked. A debugging run also found that, with the other person's camera on, the paint's box collapsed to zero height (an older rule gave it `position: relative`).

## Decision
- **One paint behind the whole main panel**, always (`paint.js` puts its box at the start of `.main`, `z-index: -1` inside the panel's own stacking context, so it sits above the panel's colour and below everything in it). It no longer moves into a card.
- **Its colours** come from the person in the spotlight (ADR 0062: two people, the other one) and melt into the new ones when that changes; with nobody in the spotlight (alone, with Aimee, three or more people) it uses the app's own blue (hue 222).
- **The spotlight card is transparent** so the paint shows through it, and the stage underneath it (the "floor is free" circle and words) is hidden while the spotlight is on, since the card's old opaque background is what used to hide it. A person's camera picture still fills the card and covers the paint, as before.
- **Not drawn** with the whiteboard on (it has its own surface) and on a phone (up to 760 px): a full-screen WebGL loop would cost its battery, and the panel keeps its flat colour there.
- **ADR 0093 is superseded**: Aimee no longer fills the spotlight when she is alone with a moderator; the spotlight rule is again ADR 0062's (two people). The shader, the frame rate, the pointer twist, the reduced-motion and no-WebGL behaviours of ADR 0092 are unchanged.

## Consequences
- A GPU draws behind the panel for the whole call on a computer, not only in two-person calls; the frame rate is capped at 30 and it stops when the panel is not visible or the tab is hidden, but the battery and frame cost were not measured.
- The text and buttons that sit on the panel (stage words, the glass bar, the ring cards) are now on moving colour; in the checks they stayed readable on the pastel palette.
- Checked in Chrome (software WebGL): the classic view alone (blue and violet paint), two people without a camera (paint in the colours of the other person, stage hidden), and two people with the other's camera on (the picture covers it); the canvas ran in each and there were no page errors. Not checked: a real GPU, Safari or Firefox, a phone, the whiteboard and shared-screen views after the change, reduced motion, or the E2E tests.
