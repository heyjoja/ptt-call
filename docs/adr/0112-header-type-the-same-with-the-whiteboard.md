# 0112 - The header's type is the same with or without the whiteboard

- Status: accepted
- Date: 2026-12-15

## Context
José: when the whiteboard is on, the letters change, mostly in the header. The type rules of ADR 0099 and 0100 (the light title, the 62% white labels, the white words) were written only for the page without the whiteboard (`body:not([data-board="on"])`). With the board on, "Aura" was bold and 28 px, the date grey, and the title small and semibold.

## Decision
- The header's words (the "Aura" title, its date and status line, the meeting title, the stage title) take the same colour, weight and shadow with or without the whiteboard.
- The stage title keeps its compact size with the board (16 px, the board's own layout), but at weight 500 with the same white and shadow, since a light weight is too thin at that size.

## Consequences
- With the whiteboard on, the header reads the same as without it; the title is the same light 300 at 30 px.
- Checked in Chrome at 1500 px by reading the computed colour, weight and size with the board on and off: the title is 300 / white / 30 px in both, the date and meeting title 500 at 62% white, and the stage title white. No page errors. Not checked: a long meeting title with the board on, the phone, other browsers.
