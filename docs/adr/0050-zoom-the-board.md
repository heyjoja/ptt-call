# 0050 - Zooming the board like a map

- Status: accepted
- Date: 2026-12-13

## Context
After ADR 0049 the owner asked for the same gestures as a map: with Command, the mouse wheel back to zoom out and forward
to zoom in; on a phone, two fingers apart to zoom in and together to zoom out.

## Decision
- Each person's view gets a `zoom` (0.1 to 6) next to its position; it is never sent to the server. Strokes and mice
  stay in board units; drawing, hit-testing for the eraser, pointer positions and the mice are all converted through the
  view. The eraser keeps the same size on screen at any zoom.
- **Mouse:** Command (or Ctrl) and the wheel. Wheel back (positive delta) is farther, forward is closer, about the
  pointer. A trackpad pinch arrives as Ctrl + wheel and uses a finer step.
- **Touch:** the two fingers that move the board also pinch: the distance between them scales the zoom about their
  midpoint, in the same gesture.
- Line widths are in board units, so they grow and shrink with the zoom.

## Consequences
Redrawing every stroke per frame while zooming (no spatial index); a very zoomed-out board with thousands of strokes may
feel slow. No zoom buttons or "reset view" yet. Mac "natural scrolling" may invert the wheel direction.

## Links
- Amends: ADR 0049. Related: ADR 0044.
