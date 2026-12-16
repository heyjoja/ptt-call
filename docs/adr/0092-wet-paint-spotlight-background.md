# 0092 - The spotlight's background as wet paint: a living gradient in the colours of the person

- Status: accepted
- Date: 2026-12-15

## Context
José asked for the background of the spotlight (the big picture of the other person when two are in a call, ADR 0062) to be like Construct Design's "Wet paint": a mesh gradient that has not dried, four colours drifting and folding into each other, twisting around the pointer. The component is React with its own WebGL loop; this app is plain JavaScript, so its shader and its behaviour were ported, not the file.

## Decision
- **The shader is the component's, unchanged** (`paint_shader.js`): four wells of colour on slow orbits, folded plane, a little grain, and the pointer twisting the paint around it and smearing it along its stroke.
- **The colours are made from the person's own hue** (the one their card already has, a stable colour per name): four soft light paints, hue shifted by 0, +25, -30 and +60 degrees (`paint_colors.js`), instead of the component's dark teal and coral. When the spotlight changes to another person the colours melt into the new ones.
- **One canvas for the whole page** (`paint.js`): it moves into whichever spotlight card is current (`showPaint`, called from `roster.js` after the card's picture is in place, so a camera picture stays above it) and is taken out when nobody is in the spotlight. The roster redraws on every message, and a new WebGL context each time would flicker and run out.
- **Cost kept low, as the component does:** 30 frames a second, at most 1.5x pixel density, only while the canvas is on screen and the tab is visible; under reduced motion one still frame that the pointer still twists without easing. The pointer is listened to on the whole panel and only counts inside the paint.
- **If WebGL is refused** (or lost until restored) a still CSS gradient of the same four colours stays behind the canvas (`wet_paint.css`).
- No library and no new dependency.

## Consequences
- A GPU draws behind the main panel while two people are in a call; on a weak phone this costs battery. The frame rate is capped, and it stops when the panel is not visible, but it was not measured.
- The glass buttons and the ring cards now float over colour instead of a flat tint; they stayed readable in the check.
- The paint appears only in the spotlight (two people); the cards, the other layouts and a shared screen are unchanged.
- Checked in Chrome (software WebGL) with two people: the canvas turned on, the gradient had moved between two captures seconds apart, the pointer bent it, and there were no page errors. Not checked: a real GPU, Safari or Firefox, a phone, the frame rate or battery, reduced motion, or the E2E tests.
