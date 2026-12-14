# 0071 - Layout of the shared screen and the whiteboard together

- Status: accepted
- Date: 2026-12-14

## Context
José: when somebody shares their screen the whiteboard can be opened at the same time. Only a shared screen takes the spotlight; only the whiteboard takes the spotlight; both together take 100% of the call, split in two (whiteboard on the left, the sharer on the right) with the side panels gone to give room; on a phone they are tabs.

## Decision
- **Screen only** (whiteboard off): the latest shared screen fills the main panel under the header (`#screen-view`, `call.css`); the people stay as the small cards at the bottom left over it, and the spotlight card of ADR 0062 steps aside.
- **Whiteboard only**: unchanged, the board fills the main panel (ADR 0044, 0049).
- **Both**: the stage becomes two equal columns, the whiteboard on the left and the screen on the right, under the speaker strip. The right panel (queue, moderator tools, rules) is hidden and the app grid loses its third column. The left rail (language, leave, your avatar) stays: it is the only way out of the meeting.
- **Phone**: a "Screen" tab (a monitor icon) appears while somebody shares, next to the Board tab, and the phone opens on it when a share starts. Tabs switch between the board and the screen; there is no split on a phone. When the share ends the phone goes back to the board or the meeting.
- `share.js` keeps `body[data-screen="on|off"]`, the big element of the latest sharer and a label "Bob's screen" / "Pantalla de Bob". The sharer's own card still shows their screen too (ADR 0069).

## Consequences
- With both open the people circles that live in the right panel (ADR 0044) are not on screen: you see the screen and the board but not who else is in the call, who has a hand up, or the moderator tools. They come back when either closes.
- Two people sharing at once: only the latest is shown big; the other is still on their card.
- Whether a phone should open on the screen by itself is a guess; it mirrors what happens with the board.
- Checked in Chrome at 1440 x 900 (screen only, split, back to screen only) and in an iPhone 13 profile (tab opens on the screen, tapping Screen hides the board). Not on a real phone or at other window sizes; the board's toolbar scrolls sideways when half the width is not enough.
