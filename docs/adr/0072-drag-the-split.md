# 0072 - Drag the line between the whiteboard and the screen

- Status: accepted
- Date: 2026-12-14

## Context
José: when the whiteboard and a shared screen are both open (ADR 0071), the split should be adjustable. The line should look invisible, and show three dots and a hand only when the pointer is on it.

## Decision
- A 14 px strip between the two columns (`#split-grip`). Nothing is drawn on it until the pointer is over it: then three dots appear in its middle and the cursor is a grab hand; while dragging it stays a hand everywhere (`body[data-dragging="split"]`).
- Dragging sets `--split` on the stage (a percentage of its width, from 20 to 80, `split.js`); the board takes that share on the left and the screen the rest.
- The strip is also a focusable separator: the arrow keys move it by 2 points, and it announces its value (`aria-valuenow`).
- The split is not remembered: it returns to 50% when the layout is entered again.

## Consequences
- Checked in Chrome at 1440 x 900: the dots show on hover, the drag moves the line to 30% and the board repaints to its new width, the arrow keys move it. Not checked on a touch screen, where the strip uses pointer events and `touch-action: none`.
- A 20% board is narrow: its toolbar scrolls sideways (as ADR 0044 already allows).
