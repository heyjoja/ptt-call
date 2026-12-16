# 0103 - The ring is grey when quiet and a still colour when speaking; nothing turns

- Status: accepted
- Date: 2026-12-15

## Context
ADR 0101 gave every card a spectral ring turning slowly all the time, and a spinning dashed ring while the person speaks. José's `circle.png` shows the cards with the coloured ring turning even when nobody speaks, and asked for: a grey ring when the person is not speaking, and, when they speak, the ring as it looks now but without turning.

## Decision
- **Quiet:** the ring is a grey ring (`rgba(110, 122, 160, .55)`), still.
- **Speaking:** the ring is the app's spectral colours (coral, yellow, cyan, violet), still, with no dashes and no turn. The face still dips (scale .94), as before.
- **Nothing rotates.** The keyframes of the turn and of the dashes are gone, so the ring needs no animation at all; the switch between grey and colour fades over 320 ms.
- Replaces the rotation parts of ADR 0101 (the 7 s turn when quiet and the 6 s spin when speaking). The circle, the 96 px size, the 3 px band and the name under the circle stay.

## Consequences
- The corner of every card no longer moves all the time, which is calmer than ADR 0101.
- "Speaking" is shown by colour alone, not by movement; in a call where several people speak at once, each coloured ring is the same still ring.
- Checked in Chrome with three people: the two quiet cards have grey rings, the speaking card (Beto, with his camera on) a coloured still ring, and no page errors. Not checked: other browsers, the spotlight thumbnail, the whiteboard circles, or reduced motion (nothing animates anyway).
