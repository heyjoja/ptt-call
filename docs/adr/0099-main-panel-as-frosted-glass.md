# 0099 - The main panel in the same frosted glass as the sidebars

- Status: accepted
- Date: 2026-12-15

## Context
With the paint behind the whole page (ADR 0097) and the sidebars as frosted glass (ADR 0098), the main panel was still a transparent hole with no edge of its own and a pale notch cut into its corner for the clock. José asked for the centre to use the same style.

## Decision
- **The main panel is a glass slab like the rail and the right panel** (`glass_panels.css`, renamed from `sidebars.css`): the same white-to-clear fill, blur, inner glow, 36 px corners and hairline rim. Because it is the big surface and the paint is the point of the design, it is lighter than the narrow slabs: almost no navy cast and only a slight darkening (brightness .92 against .74), so the colours still read through it.
- **The clock** loses the notch that was cut into the panel's corner in the page's pale colour; it is now just a glass pill (dark frosted glass, white words) inside the corner.
- **The words that sit straight on the panel** (the title block "Aura", "The floor is free" and its hint) move from the pale glass chips of ADR 0095 to the same dark frosted glass as the cards, with white words; this replaces those chips.
- `wet_paint.css` no longer makes the main panel transparent nor carries the chips. Computers only (from 761 px).

## Consequences
- The three panels read as one family; the pale page colour shows only in the gaps, and the corner of the main panel is no longer interrupted.
- The glass over the paint is one more large backdrop blur on a moving canvas; no measurement of its cost.
- The glass slightly dulls the paint inside the main panel compared with the gaps between panels.
- Checked in Chrome (software WebGL) at 1500 px: the classic view alone and two people in the spotlight, no page errors. Not checked: the whiteboard view (the panel's glass over the board), a poll, a shared screen, the other person's camera on, the notes and agenda over the panel, other browsers, or the E2E tests.
