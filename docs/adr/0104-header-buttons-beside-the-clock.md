# 0104 - The header's buttons next to the clock, and the panel button round like the others

- Status: accepted
- Date: 2026-12-15

## Context
José's `error4.png` and `error5.png` show the record and link buttons floating about 60 px away from the clock pill in the corner, and, with the right panel closed, the button that opens it as a white rounded square (40 by 36 px) unlike its two round 44 px neighbours.

## Decision
- **The buttons sit 12 px from the clock.** The header keeps 100 px free on its right (it was 150), so with the right panel open the link button ends 12 px before the clock pill. With the panel closed it keeps 152 px, which leaves room for the extra button.
- **The button that opens the right panel is a round white 44 px button** with the same blue icon, shadow and height as the record and link buttons, placed right after them and 12 px before the clock (it was a 40 by 36 px rounded square, 70 px away). The close button inside the panel is round too (40 px glass key).
- Computers only (from 761 px); the phone's header is unchanged.

## Consequences
- The three buttons and the clock read as one group in the corner. The measured gaps are 8 px between buttons and 12 px to the clock, in both states.
- A shorter title area on the left: the header's words have 50 px less room before they would meet the buttons, which only matters for a very long meeting title (not checked).
- Checked in Chrome at 1500 px, the panel open and closed, by measuring the boxes and looking at captures. Not checked: other widths, the spotlight header's chips beside the buttons, or a phone.
