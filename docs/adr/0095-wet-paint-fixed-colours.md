# 0095 - The wet paint in four fixed colours, and the words on it on a little glass

- Status: accepted
- Date: 2026-12-15

## Context
ADR 0092 and 0094 made the paint's colours from the hue of the person in the spotlight, or the app's blue. José gave the colours he wants, as the Wet paint component's setting: `conic-gradient(#0a1a3c, #2f6bff, #bfe6ff, #f4f7fb)` (deep navy, blue, light blue, near white), and asked that the colour be respected.

## Decision
- **The four colours are fixed** (`paint_colors.js`): `#0a1a3c`, `#2f6bff`, `#bfe6ff` and `#f4f7fb`, in the component's order (its first well, the heaviest, is the navy). They no longer depend on who is in the spotlight, so the colour-from-hue code and the melting between palettes are gone (this replaces the colour rule of ADR 0094; its placement behind the whole panel stays).
- **Words on the paint sit on a little glass.** The paint runs from deep navy to almost white, and the dark title, the stage's words and the hint were unreadable on the dark parts. On a computer, outside the whiteboard view, the "Aura" title block, "The floor is free" and its hint get a translucent white backing with a blur and a light edge, like the button bar, and the hint is a little darker.
- `roster.js` now imports `paint.js` itself (it had only been loaded through the function it no longer calls).

## Consequences
- The panel is much darker and more saturated than the pale app around it; the glass pieces (bar, ring cards, word backings) keep it readable but it is a strong change of tone.
- Text that is not in those three places and sits on the paint (for example a poll or a shared screen's labels) was not checked against the dark parts.
- Checked in Chrome (software WebGL): the classic view alone and two people in the spotlight both show the four colours moving, the words readable and no page errors. Not checked: a real GPU, other browsers, a poll or notes on the panel, reduced motion, or the E2E tests.
