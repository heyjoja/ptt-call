# 0041 — The Aura isologo

- Status: accepted
- Date: 2026-12-12

## Context
The project is becoming Aura. The owner's `logo.png` shows soft, translucent, overlapping ellipses in violet, blue and cyan above the word AURA. They asked for a similar mark, the isologo only, without the name.

## Decision
- A first redraw as an inline SVG was rejected; a second version cut the mark out of `logo.png`. The owner then supplied the final picture themselves as `static/logo.png` (1408x1408, 1.7 MB) and asked to use it.
- That file is too heavy to serve (ADR 0031: slow networks, the service worker keeps every static file), so the original is kept untouched in `design/aura-logo-1408.png` (not served) and `static/logo.png` is a 160x160 copy cut to the mark (about 48 KB).
- The picture does not really have transparency: a grey-and-white checkerboard is painted into its pixels. In the page it is clipped to a circle slightly inside the mark (`clip-path: circle(46%)`) and blended with `multiply`, so the white squares melt into the light bar. A faint dither can still show at the very rim.
- The word AURA is not drawn: the page already says it in its heading and title (ADR 0040).

## Consequences
- When a real transparent PNG or SVG exists, replace `static/logo.png` and drop the clip and blend rules in `style.css`.
- 48 KB more for the first load; the service worker keeps it afterwards.
- A change to `static/logo.png` by hand must keep it small: do not put the full-size picture there.

## Links
- Related: ADR 0031, 0040

## Revision (2026-12-15)
`static/logo.png` had grown back to the full 1408 px picture (558 KB). ADR 0128 replaced it with `static/logo.webp` (256 px, 6 KB).
