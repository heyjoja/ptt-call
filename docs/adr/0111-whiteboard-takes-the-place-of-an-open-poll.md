# 0111 - The whiteboard takes the place of an open poll

- Status: accepted
- Date: 2026-12-15

## Context
José: the poll was still open and he could not show the whiteboard. The poll's CSS hid the board while the poll was open (`body[data-poll="on"] .board { display: none }`), and the poll only goes away when it is closed or hidden, which the moderator had not done. So the whiteboard button seemed to do nothing.

## Decision
- While the whiteboard is shown, the poll's panel is hidden and the whiteboard takes its place. The poll is **not** closed or hidden: its votes keep running and the poll comes back on the same spot when the whiteboard is hidden again.
- Only the display changed (`poll.css`). Nothing on the server changed, so no votes or counts are lost.

## Consequences
- With an open poll, people who vote while the board is up still vote; they see the poll again when the board goes away.
- Open question for José: should showing the whiteboard also *close* the poll (ending the votes), instead of only covering it? Not changed, because it would end a vote without the moderator asking.
- Checked in Chrome at 1500 px: with a poll open, turning the board on shows the whiteboard, the poll panel is hidden (display none), and turning it off brings the poll back. No page errors. Not checked: the phone's tabs, the poll beside a shared screen, other browsers.
