# 0100 - The main panel's titles in the "Alarm cards" type

- Status: accepted
- Date: 2026-12-15

## Context
The main panel became frosted glass (ADR 0099), but its words were still the app's usual semibold and grey. José asked for the text and the main titles of the panel to follow the same component: Construct Design's "Alarm cards", whose big time is light, tightly set and tabular, with small labels in 62% white and a soft shadow.

## Decision
- **Light, tight titles:** "Aura" (30 px), the stage's title ("The floor is free", up to 44 px) and the call clock's numerals (22 px) are Poppins **light 300** with letter-spacing -0.035em, line-height 1.1, tabular numerals for the clock and a soft shadow (`0 1px 16px rgba(0,0,0,.16)`), as the component's `.alc-time`.
- **Small labels:** the date, the meeting title, the connection chips' line and the stage hint are weight 500, letter-spacing -0.01em, in white at 62% (the hint at 75% because it sits on its own glass chip), as the component's `.alc-label`.
- **The stage's chips** ("Speaking: nobody", the turn timer) become the same dark frosted glass as the title's chip, with white words.
- **A font file is added:** `vendor/fonts/poppins-latin-300-normal.woff2` (7.8 KB), from the same `@fontsource/poppins` 5.3.1 package the other weights came from (the 400 file in that tarball is byte-identical to the vendored one), listed in `vendor/README.md` and declared in `style.css`. Without it the browser had no light weight to use.
- Computers only (from 761 px), and not with the whiteboard on, as the rest of the glass.

## Consequences
- The big title on its glass chip is now a wide rounded block; with a long translation it may take more width.
- The page loads one more small font file, only when a light title is shown.
- The right panel's titles ("Cola de la palabra", the tool card's heading) were not changed: José asked for the main panel.
- Checked in Chrome at 1500 px (the classic view; the font applied, `fonts.check` true, no page errors). Not checked: the spotlight's header, a long title in English or with a meeting title and agenda, other browsers, or the E2E tests that read the title's style.
