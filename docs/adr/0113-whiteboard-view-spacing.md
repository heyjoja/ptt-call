# 0113 - Air between the elements of the whiteboard view

- Status: accepted
- Date: 2026-12-15

## Context
José's `error10.png` and `error11.png` show the whiteboard view with its elements stuck together: the "Speaking: nobody" pill only 2 px under the clock pill, the status banner, the speaker row, the drawing tools and the board packed with 8 px gaps. The pill also kept the old white chip that the classic view had lost in ADR 0102.

## Decision
- The speaker row starts 30 px lower (it was 10 px), so it clears the clock and its buttons: the gap from the clock's bottom edge to the row went from 2 px to 32 px.
- 16 px between the speaker row and the drawing tools (it was 8 px), 14 px between the tools and the board (it was 8 px).
- The "Speaking: nobody" line and the turn timer lose their white chip with the whiteboard on too, like the classic view (white words, no box).
- Computers only (from 761 px), in `glass_panels.css`; `board.css` is left alone.

## Consequences
- The board is 38 px shorter in height (the extra spacing), which is the price of the air; the drawing keeps its 16:9 shape and shrinks a little.
- Measured in Chrome at 1500 by 820 px with the board on, with and without the status banner: 32 px under the clock, 16 and 14 px between the rows, and no overlaps; screenshots checked. Not checked: the board in full screen, a smaller window height where the board is cramped, the phone, other browsers.
