# 0068 - Whiteboard: shapes, text and export as an image

- Status: accepted
- Date: 2026-12-14

## Context
José asked the whiteboard to (1) create shapes (lines, circles, squares), (2) accept text and (3) export everything drawn as an image. It was pen and eraser only (ADR 0044).

## Decision
- **One model.** A shape or a text is a stroke with a `kind` (0 pen, 1 line, 2 rectangle, 3 circle, 4 text) and, for a text, its `text`; a stroke on the wire is `[id, user, color, width, points, kind, text]`. A line has its two ends, a rectangle its two corners, a circle its centre and a point of its edge, a text its top left corner (`board_shapes.js`). The colour and width settings apply to all; for a text the width is its size (18, 36 or 84 px of board).
- **Tools.** Line, rectangle, square (a rectangle whose sides stay equal), circle, text, next to pen and eraser. A shape follows the pointer while it is drawn, and is sent when the pointer is released (others see it then, not while it grows; pen strokes are still watched live). A text asks its words with the browser's own prompt after the tap, and is at most 200 characters.
- **Eraser** removes a shape by touching its outline (a circle's ring, a text's box); **undo** works on them as on strokes.
- **Server.** `kind` and `words` are validated in `board_msg.py` (a shape has four numbers, a text one place and its words, a stroke without kind has no words); the board file gets `kind` and `text` columns, and a board saved before this opens and keeps its strokes as pen strokes. Limits are unchanged (5000 strokes).
- **Export.** A download button draws every stroke, on white, inside the box around them plus a margin, up to 4000 px a side, and the page downloads it as `whiteboard-<date>.png` (`pizarra-` in Spanish). It is made on the device: nothing goes to the server and it is not kept in the meeting folder. An empty board says so.

## Consequences
- The text prompt is the browser's dialog: plain, but works on a phone and in every language.
- A text cannot be edited or moved once placed (erase it and write it again); shapes cannot be moved or resized.
- A circle is drawn from its centre, not from a corner; Shift does nothing (the square has its own tool because phones have no Shift).
- Checked in Chrome with two people: every kind reaches the other person, the eraser removes a circle, the PNG downloads and shows everything. Not tried on a phone, and the board tests for the client are manual (no JS test runner).
