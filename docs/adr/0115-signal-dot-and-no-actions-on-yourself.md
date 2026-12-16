# 0115 - The connection as a small dot, and no actions on your own card

- Status: accepted
- Date: 2026-12-15

## Context
José asked for two things: the connection should not be three little bars but a green or red dot, so the mark can be smaller; and a person cannot give themselves the floor, nor make themselves a moderator, so those buttons must not appear on one's own card.

## Decision
- **The connection is a dot** 11 px wide, with a ring in the panel's dark colour: green for a good link, amber for a medium one, red for a bad one, grey while unknown. The three bars of ADR 0032 stay in the page (hidden) so the code that updates them and the words in its tooltip and screen-reader label are unchanged. It sits at the lower left of the circle's rim, mirroring the voice agent's dot at the lower right, and replaces the bars everywhere they showed (the cards, the small circles beside the whiteboard, the spotlight header).
- **No actions on your own card:** `memberActions` returns nothing for yourself (no "give the floor", no "make moderator", no "remove moderator"). The server agrees: a moderator's `give` aimed at themselves is ignored (`moderation.py`); an appointment already refused a target that has a role, and only the main moderator can appoint.
- Tests are written (`tests/test_give_to_self.py`) but were not run.

## Consequences
- A moderator takes the floor for themselves the usual way (the talk button, or the queue); there is no shortcut from their card.
- The dot says the level by colour alone, which is harder for colour-blind people than the bars' heights were; the level is still in the dot's title and its label.
- Checked in Chrome with three people: green dots at the lower left of each circle, the agent's amber dot at the lower right, and no buttons on the card marked "tú" (zero), while the others' cards kept theirs. No page errors. Not checked: amber and red levels on a real weak link, the small circles beside the whiteboard, the spotlight header, other browsers.
