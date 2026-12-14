# 0042 — The entering screen has the colour of the app

- Status: accepted
- Date: 2026-12-13

## Context
The entering screen (ADR 0036) was plain white, while the app is made of light blue-grey panels (`--panel`, #f7f8fb). The owner wants the loading screen to match the app's background for coherence. The animation page (`animation/loading.html`) is the owner's own export and paints its own white background, which must not be edited.

## Decision
- `.entering` uses `var(--panel)`.
- The frame has `mix-blend-mode: multiply`, so the animation page's white multiplies into the colour behind it and disappears, while its dark shapes stay as they are.
- "The app background" is read as the panel colour, because the panels cover almost all of the screen; the page body itself is white. If the white is wanted instead, use `var(--bg)` in `.entering`.

## Consequences
- An animation with light colours would be darkened a little by the multiply. The current one is black on white, so it is unaffected.
- Browsers without `mix-blend-mode` (none that the app supports) would show the white page.

## Links
- Related: ADR 0036 (entering screen)

## Revision (2026-12-13)
At the owner's request the near-black of the animation's shapes (`#070707`, six fills in `animation/loading.html`) was first
changed to a dark grey from the palette of astrolle.com and then, the owner preferring it, to the blue `#1455c6`. The file was
edited by hand, so a replacement animation needs the same change.
