# 0091 - The people's cards as ring avatars: a thin grey ring that spins in colour while they speak

- Status: deprecated (superseded by ADR 0101: circular 96 px cards with the colours turning slowly when quiet)
- Date: 2026-12-15

## Context
José asked for the people's cards to look like Construct Design's "Ring avatar" (a face in a rounded square inside a ring), with the ring's animation running while the person speaks, and thinner lines so they take little room. The component is React; this app is plain JavaScript and CSS, so the look and the motion were brought over, not the file.

## Decision
- **A card is a rounded square** (about 112 px in the call view) with the person's face in it: the camera when it is on, otherwise their initials on a tinted plate, inside a ring 3 px thin (the component's is about 6 px at that size).
- **Quiet: the ring is grey. Speaking: the colours come in as dashes that spin like a loader (6 s a turn; the component's own 0.95 s, and then 2.4 s, looked too fast to José) and the face dips slightly** with the component's spring. "Speaking" is the person who holds the floor or whose audio is arriving. The component's slow turning colour ring ("something new") is not used: nothing is new about a person.
- **Colours** are the app's Aura ones (coral, yellow, cyan, violet), not the component's iOS spectrum.
- **Name, badges and signal** sit on the ring's edge (the name centred at the bottom, the badges and the signal bars at the top corners) instead of inside the picture; the old glow around a speaking card and around the avatar was dropped for these cards, the ring replaces it.
- **Built** with one small element added by `roster.js` (`ring.js`: the band and its two layers) and `ring_avatar.css`, loaded last. The ring is a masked band whose colours rotate inside it, so the band keeps its rounded-square shape. Reduced motion stops the spinning and shortens the transitions.
- **Where:** the cards at the bottom left of the call, your thumbnail over the spotlight, and the two-column cards on a phone. The big spotlight picture (two people) and the small circles shown next to the whiteboard keep their look.

## Consequences
- The cards are shorter than before (a square, not 3:4), so the row of people takes less height.
- `:has()` is used to find the speaking card by its avatar; browsers older than 2022 show the floor holder's ring only.
- Checked in Chrome with three people (quiet, one speaking with their camera on) at desktop width, with two people (the thumbnail over the spotlight) and at phone width. Not checked: the whiteboard circles after the change, Safari and Firefox, a card with a long name or many badges, a shared screen on a card, or the E2E tests that expect the old cards.
