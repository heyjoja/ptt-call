# 0062 - With two people, the other one is the spotlight

- Status: accepted
- Date: 2026-12-13

## Context
José: when only two people are talking, the person on the other side is always in the spotlight, as in `index2.png` (the other person fills the panel, you are the small thumbnail).

## Decision
- On any screen with the whiteboard off, when the meeting has exactly two people (voice agents do not count), the whole main panel is the other person's picture, edge to edge: their camera if it is on, their initials otherwise. The header (Aura, date, link) floats over it and the clock tab is cut into its top-right corner, as in the reference.
- Cards of the people in the call are never removed (José, after a version that hid yours): your own card stays as a small 3:4 thumbnail with a white border at the bottom left over their picture, like the doctor in the reference. The other person's name, role star and signal move up to the header, beside the link button (`#spot-info`, filled by `roster.js`); the moderator actions float above your thumbnail (beside it on a phone).
- `roster.js` marks that tile `spot` and sets `body[data-spotlight]`; `call.css` does the layout. With three or more people or with the whiteboard on, nothing changes. On a phone the clock is only its pill, below the tabs.

## Consequences
- The stage's own text (who has the floor) is hidden behind the picture.
- The camera is captured at 640x480 (ADR 0061), so it looks soft when it fills the panel.
