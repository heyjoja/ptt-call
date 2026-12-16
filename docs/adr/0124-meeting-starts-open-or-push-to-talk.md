# 0124 - The creator chooses how the meeting starts: open microphones or push to talk

- Status: accepted
- Date: 2026-12-15

## Context
Until now every meeting started with a floor (one speaker at a time) and a moderator could open the microphones afterwards with the switch of ADR 0028. José asked that, when a meeting is created, the creator decides whether it starts with open microphones (the default) or with push to talk, using a name an ordinary person understands rather than the initials PTT.

## Decision
- **The create form has a section "Cómo se habla" ("How people talk")** with two choices shown as frosted pills with a radio light: **"Micrófono abierto"** ("Open microphones", "Todos pueden hablar a la vez", chosen by default) and **"Pulsar para hablar"** ("Push to talk", "Una persona a la vez: se pide la palabra y se habla por turnos").
- **Server:** the create request takes an optional `mode` of `open` or `ptt` (`rules.py`). `open` starts the room with `duplex` on and saves it (`Room.start_open`), so it survives a restart; `ptt` or no `mode` starts as before. The API's own default stays push to talk, so existing callers do not change; only the form's preselected choice is open.
- The moderator's switch for open microphones stays: the choice at creation is only where the meeting starts.
- The browser test helper chooses push to talk when it creates a meeting (`#new-mode-ptt`), because the suites test the floor.

## Consequences
- A meeting created from the page now starts open unless the creator picks push to talk: people can talk at once from the first moment, and the floor queue is the raised hands.
- Tests are written (`tests/test_meeting_mode.py`: open, push to talk, no choice, an unknown mode refused, a restart keeping open) but were not run. Browser tests that create a meeting through the form without the helper (`test_create.py`, `test_rules.py`, `test_entering.py`) now create open meetings; they may need to pick push to talk if they assume a floor.
- Checked for real: through the form, a default meeting started with open microphones (`duplex` true) and one with push to talk chosen started with a floor (`duplex` false), no page errors, and the form was looked at in Chrome. Not checked: the rest of the live behaviour of an open meeting created this way (audio between two people), the phone's look of the new section, English, other browsers.
