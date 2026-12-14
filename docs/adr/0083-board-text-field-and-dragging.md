# 0083 - Text written on the board itself, and shapes and texts that can be dragged

- Status: accepted
- Date: 2026-12-14

## Context
José: shapes and texts of the whiteboard (not pen strokes or lines) should be draggable to arrange them, and the text must be written on the board, not in a browser pop-up, which was a bad experience (ADR 0068 used `prompt()`).

## Decision
- **Text on the board.** With the text tool a tap opens a field exactly where it was, in the chosen colour and at the size the text will have, with a dashed underline and the placeholder "Type here". Enter, or a tap elsewhere, puts the text on the board for everybody; Escape drops it. An accent or an input method being built (composition) does not count as Enter. The browser pop-up is gone (`board_text.js`).
- **Dragging.** A new "Move" tool (crossed arrows) picks up whatever shape or text is under the pointer, its inside included (the topmost first), and drags it; over something that can be moved the cursor is an open hand and while dragging a closed one. Rectangles, squares, circles and texts can be dragged; pen strokes and straight lines cannot (`board_move.js`).
- **How it travels.** The shape follows the pointer on this screen at once; on release one message, `wb_move` (id and how far), goes to the server, which slides the shape (keeping its layer), saves it and tells everybody where it is. Others see it jump when it is released, not while it is dragged. If the server refuses (it would leave the plane) or the shape is gone, the sender is told where it really is. Anybody can move anybody's shape, as anybody can erase it. A move is not undone by undo.

## Consequences
- An existing text cannot be edited, only moved or erased and written again.
- The move tool takes the place of the eraser for those shapes only: erasing is still its own tool.
- A text field open while the board is zoomed or panned stays where it opened; tapping elsewhere finishes it.
- Checked in Chrome with two people: the field opens at the tap (120, 320 at a tap on 120, 320), no browser dialog opens, Enter, a tap elsewhere and Escape do what they say, the hand shows over the rectangle and the text but not over a line or a pen stroke, a dragged rectangle and text move for the other person live and after a reload, and the line and the pen stroke stayed. Server rules were checked with a script and unit tests were written (`tests/test_board_move.py`) but not run. Not checked: a touch screen, zoomed boards, or the E2E tests that draw on the board.
