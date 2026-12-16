# 0101 - The people's cards as circular ring avatars with the colours turning slowly

- Status: accepted, partly superseded by ADR 0103 (the rings no longer turn: grey when quiet, a still colour when speaking)
- Date: 2026-12-15

## Context
ADR 0091 made the cards ring avatars in a rounded square, with a grey ring when quiet and spinning dashes when speaking. José asked to change the cards to the component with its own settings: `<RingAvatar shape="circle" size={96} turn={7} />`.

## Decision
- **A circle, 96 px**, with the face (the camera, or the person's coloured initials filling the disc) inside a ring 3 px thin. The band is thinner than the component's (about 4.6 px at that size) because José asked earlier that the lines take little room.
- **Quiet: the spectral ring turns slowly, one turn in 7 s** (the component's "something new" state, with `turn` 7). **Speaking: the colours break into dashes that spin like a loader and the face dips** (as in ADR 0091), at one turn in 6 s, the speed José chose; the slow turn is switched off meanwhile so the two do not add up to a faster spin. The grey "seen" state is not used.
- **The name sits under the circle**, like the component's caption (a dark glass chip, up to 130 px), the badges and the signal bars at the top corners, as before. The card is 96 px wide in every layout, including the two columns of a phone, centred in its cell.
- **Colours** are the app's Aura ones, not the component's iOS spectrum. Reduced motion stops both the turn and the spin.
- This replaces the squircle, the grey quiet ring and the 112 px cards of ADR 0091. The component's sound, press-to-open and autoplay were never brought.

## Consequences
- A ring turning all the time on every card is constant motion in the corner of the screen; it is a CSS animation, cheap, but it is more movement than a grey ring.
- The card is smaller (96 px, name below), so the row takes a little less width but more height because of the name.
- Checked in Chrome with three people (quiet, one speaking with their camera on) at desktop width and a phone width, no page errors. Not checked: the spotlight thumbnail and the whiteboard circles after the change, long names, other browsers, or the E2E tests that expect the old cards. A first version made the initials a thin vertical ellipse (a grid alignment quirk with absolute children); fixed with explicit sizes.
