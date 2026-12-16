# 0126 — The entering screen is an announce pill with phrases

- Status: accepted
- Date: 2026-12-15

## Context
The entering screen (ADR 0036, colour ADR 0042) played a Lottie animation from `animation/loading.html` (267 KB, in an iframe) and always lifted at the end of a turn. The owner wants the Construct Design "Announce pill" instead, saying phrases before the meeting shows, with 4 seconds on screen and more than a thousand different phrases.

## Decision
- The screen is the pill, written in plain HTML/CSS/JS (the project has no React): `announce_pill.css` keeps its motion and timing (a light travelling round a gradient border, with its glow); colours are the app's blues, the font is the app's Poppins. The press ring, click sound and self-play are left out: it is not pressable.
- It always stays 4 seconds, and lifts after that once the connection and the radio sound are ready (at most 15 s, as before). The phrase changes about every 1.35 s.
- Phrases are composed: 30 templates x 46 things per language (1380 each), in `phrases_en.js` and `phrases_es.js`, picked at random and never repeated twice in a row. Spanish things carry their article and no template puts "a"/"de" before them, so there is never "a el".
- Same exceptions as before: no screen with reduced motion, lite mode, or `PTT_LOADING_ANIMATION=0`. Screen readers hear only "Entering…", not the changing phrase.
- Removed: `animation/loading.html`, its route, the Dockerfile copy, the iframe, the Lottie hook. Phone widths wrap the pill and hide its dot.

## Consequences
- Replaces the animation part of ADR 0036 and the colour/blend of ADR 0042; a designer no longer swaps a file to change the screen.
- Every entry costs 4 s even when the meeting is ready sooner (it was 3.6 s).
- Some combinations are whimsical ("Loading the patience"); that is intended.

## Links
- Supersedes in part: ADR 0036, ADR 0042
