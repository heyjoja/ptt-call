# 0044 - Shared whiteboard in the centre of the meeting

- Status: accepted (shown only when a moderator turns the board on: ADR 0047)
- Date: 2026-12-13

## Context
The owner wants the middle of the page to be a whiteboard that everybody in the meeting edits at the same time, saved
in `data/<code>/whiteboard.sqlite`, with the people moved to the right panel and each person's mouse visible on the
board. First version: freehand drawing and erasing only (confirmed by the owner).

## Decision
- **The server owns the file.** `data/<code>/whiteboard.sqlite` (stdlib `sqlite3`, same rules as `chat.sqlite` in ADR
  0030: folder 0700, file 0600, WAL, parameterised queries, a failing disk is logged and the board goes on from memory).
  Table `strokes(id, user, color, width, points, erased)`.
- **The WebSocket that exists carries everything.** Messages: `wb_pts` (live pieces of a stroke, relayed, never stored),
  `wb_stroke` (the finished stroke: stored, then broadcast to everybody with its server id), `wb_erase`, `wb_undo`
  (the server erases the person's own last stroke and broadcasts `wb_erase`) and `cursor` (relayed to the others,
  never stored). A person who joins or resumes receives one `wb_state` with every live stroke.
- **The server orders every change**, so no CRDT or merge is needed: an erase of an erased stroke does nothing.
- **Board space:** 1600 wide with integer points; every screen fills its whole board area, so the height it shows follows its window (600 to 3600 units). A stroke far down may be out of view on a shorter screen. (First built as a fixed 1600 x 900; changed on 2026-12-13 because it left empty bands. Later made an endless plane you can move around in: ADR 0049.)
- **Colour** is an index into a fixed palette (never free text); width 1-24.
- **Limits (server side, never trusted from the client):** 512 points per stroke, 5000 live strokes and 400 000
  numbers per board, and at most one `cursor` / `wb_pts` per person every 25 ms. The author of a message is always
  the connection's user.
- Anybody present can draw and erase anything; undo removes only your own last stroke.

## Consequences
- Needs no new dependency. The page grows by a few small modules; the first load budget of ADR 0031 is checked.
- The board file can hold sensitive drawings: the `data/` privacy rule of ADR 0030 applies to it.
- Not in this version: shapes, text, notes, images, pan and zoom, "clear all", export, offline drawing.
- A phone competes between drawing and scrolling: the board gets its own tab there.

## Links
- Rejected alternative: ADR 0045 (sqlite-sync, sqlite-js). Layout of the people: ADR 0046. Related: ADR 0030, 0031.
