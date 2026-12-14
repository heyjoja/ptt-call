# 0059 - Call time at the top left of the stage

- Status: accepted
- Date: 2026-12-13

## Context
José supplied a reference (`index2.png`) where the centre of a call shows the elapsed time in a pill at a top corner: a red dot and `04:45`.

## Decision
- The stage shows the call time as a tab cut into its top-right corner, as in the reference: a red dot and `mm:ss`, the colour of the panel it sits in, holding a lighter pill (a second background, as in the reference), with concave joins to the stage edge (`#call-time`, `components.css`). (First built top-left; moved right after José checked the reference again.)
- Double background: the page is a blue-grey (`--bg: #cfd9ea`) and the panels on it are lighter (`--panel: #eef2fa`), so the tab matches the panel.
- The clock counts from when the call began: the meeting's creation. Every snapshot carries `elapsed` seconds (`room.py`, `started` set by `Hub.create`) and the page derives the start from it (`render.js`), so a reload or a late joiner sees the true time. The start is the meeting's saved creation time (`created_at`), so the clock does not restart when the server restarts or when the meeting comes back from disk after everybody left (first version restarted it each time). With `PTT_DATA_DIR` empty nothing is saved, so a restart still ends the meeting anyway.
- It holds only digits, so it needs no message in `lang_*.js`. The turn countdown (`#timer`) stays as it was.

## Consequences
Every panel colour changes slightly.
