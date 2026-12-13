# 0047 - The whiteboard is opt-in: a moderator shows it with a button

- Status: accepted
- Date: 2026-12-13

## Context
ADR 0044 and 0046 made the board the centre of every meeting. The owner corrected this: the board must not appear by
itself. The default view is the previous one (big stage, participant tiles in the middle); a whiteboard icon, visible
only to moderators, shows the board for everybody.

## Decision
- `Room.board_on` (default false) is in every snapshot as `board`. The moderator message `{"type": "board", "on": bool}`
  goes through the same role check as the other moderator powers (`Moderation._board`); a participant gets `forbidden`.
- While hidden the server ignores `wb_*` and `cursor` messages. Hiding keeps every stroke (file and memory).
- The page sets `body[data-board]` to `on` or `off`. Only `on` applies the board layout of ADR 0046 (circles in the right
  panel, thin speaker strip, Board tab on phones); `off` is the classic page, with the roster moved back to the middle.
- **The flag is saved** in `chat.sqlite` (`meeting.board`, schema version 2), written with the rest of the room state, so a
  restarted meeting shows the board only if it was on. A file saved before version 2 gets the column when it is opened
  and starts hidden. (The first version used a shortcut: shown if there were strokes; replaced on 2026-12-13.)

## Consequences
ADR 0044 and 0046 describe the layout used when the board is on, not the default. Hiding the board never deletes the drawing.

## Links
- Amends: ADR 0044, ADR 0046.
