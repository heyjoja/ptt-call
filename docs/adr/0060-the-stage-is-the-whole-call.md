# 0060 - The stage is the whole call

- Status: accepted
- Date: 2026-12-13

## Context
José, following the reference `index2.png` (ADR 0059): the main panel must be 100% of the call, the header (Aura, date, "Live", link quality) stays on top, the share button becomes only an icon, the call time lives in the main panel, the buttons keep floating, and the participants appear as the doctor does in the reference (a small thumbnail over the video).

## Decision
- On wide screens (above 760 px) the whole main panel (`<main class="main panel">`) is the call: it wears the stage's gradient and the stage card inside it loses its own look (`call.css`). The header stays on top, with room left for the clock tab; the call buttons float inside the panel.
- The roster stays where it is in the markup but is placed over the stage's bottom-left as a row of small rounded thumbnails (3:4, white border). Its title stays for screen readers. Phones keep their layout (ADR 0023).
- "Share meeting link" is an icon button; its words stay for screen readers and tooltip, and the "Link copied" feedback turns the icon green and updates those words.
- The call time is a tab cut into the main panel's top-right corner (ADR 0059), in the page colour.

- The whiteboard uses the same panel: with it on, the board fills the main panel under the header and the clock tab stays at the panel corner; people stay as circles in the right panel (ADR 0044) and the call buttons keep their own strip under the board. Full screen (ADR 0048) keeps its own card.

- The round call buttons are frosted glass (translucent white, blur, thin white border) and 40-46 px on wide screens, like the buttons over the video in the reference; the talk button is a frosted-glass pill with the blue microphone, solid only when it means something: green while talking, amber while preparing.

- The stage (and the spotlight picture) leave room at the bottom for the tallest card, measured by the page (`--cards`), so the people's cards never sit over their words; the text moves up instead.

## Consequences
With many people the thumbnails can reach the floating buttons; no wrapping or scrolling is done yet. E2E tests that measure tiles or the share text may need review.
