# 0048 - Board full screen

- Status: accepted
- Date: 2026-12-13

## Context
The owner wants a button at the top right of the whiteboard that shows it full screen, leaving on screen only the board,
its tools and the call buttons.

## Decision
- A button in the board's top-left corner sets `body[data-boardfull]` to `on` / `off`. In `on` the stage card (which holds
  the board) is `position: fixed` over the whole page, the speaker row is hidden and the button bar floats above it.
  Escape, the same button, or hiding the board leaves it.
- It is a layout, not the browser's Fullscreen API, so it works on an iPhone and keeps the call buttons usable. It is
  per person: nobody else's screen changes.

## Consequences
The browser's own chrome stays visible (no real full screen). The board also needs no server change.

## Links
- Related: ADR 0044, 0047.
