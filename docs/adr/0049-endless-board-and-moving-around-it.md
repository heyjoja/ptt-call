# 0049 - An endless board you move around in

- Status: accepted
- Date: 2026-12-13

## Context
The owner wants to move inside the whiteboard to get more room: with Command held and dragging (the pointer becomes an
open hand), and on a phone with two fingers, "in the endless space that is the screen".

## Decision
- **The plane:** coordinates are signed integers from -100 000 to 100 000 on both axes (server `LIMIT`, checked in
  `board_msg.py`). Strokes and mice are sent in these board units, so everybody agrees whatever part they are looking at.
- **The view:** each person has their own window onto the plane (`view.x`, `view.y`; 1600 units wide, as tall as their screen
  allows, ADR 0044). It is never sent to the server and nobody else's screen moves. It starts at the origin.
- **Mouse:** Command (or Ctrl) held, the pointer shows an open hand over the board (a closed one while dragging) and the
  drag moves the board. Ctrl+click is a right click on a Mac, so the context menu is turned off over the board.
- **Touch:** one finger draws or erases as before. A second finger cancels the stroke the first one began (kept only if
  others already saw part of it) and the two move the board by their midpoint. Zoom is ADR 0050.
- Mice of other people are placed through the view, and move with it.

## Consequences
- Moving redraws every stroke once per frame (no spatial index; fine for the board limits, to be measured on big boards).
- There is no minimap or "back to the start" button yet, so a person can get lost far from the drawing.
- The plain wheel / trackpad scroll does not move the board.

## Links
- Amends: ADR 0044 (board space). Related: ADR 0047, 0048.
