# 0052 - A LiveKit voice agent (Aimee) joins every new meeting, silently

- Status: proposed
- Date: 2026-12-13

## Context
The owner has a LiveKit voice agent, Aimee (`agent_name="Aimee"`, deployed in the same LiveKit Cloud project as the app),
and wants her to be in the call for now, connected like any user, saying nothing; she only shows as a name circle.

## Decision
- `PTT_AGENT=<agent name>` (empty = off). When set, every access token the app mints carries a room configuration that
  dispatches that agent. LiveKit applies it when the token creates the room, so the agent joins once per meeting, with no
  extra API call and no extra process in the app.
- She is listed as a **guest**: `Room.guests` goes out in every snapshot, the page draws her circle with the people, and
  nobody can join under her name. She is not a member: she has no floor, hand, role, signal or moderator actions, and
  she does not keep a meeting open (the idle monitor counts people only).
- ~~The tile is not proof~~ (superseded by ADR 0054): the tile now shows only while the agent is present and sending a heartbeat.
- **Silence is the agent's own code, not the app's.** The app does not control what she says. In her deployed code, remove
  `on_enter` (the greeting). A realtime model still answers anybody who talks to her; to keep her fully mute also call
  `session.output.set_audio_enabled(False)` after `session.start(...)`.

## Revision (same day)
- A guest's tile has no actions (no "Give floor", no "Make moderator") and no signal bars; the server already ignored both.
- The list is always: you, then the guests, then everybody else (the others keep the server's alphabetical order).
- All participant tiles have the same size (equal grid rows, whatever the tile holds) and the name on a tile is 10 px.

## Consequences
- LiveKit Cloud inference is billed per use while she is in a room.
- Turning it off: empty `PTT_AGENT` and restart the server.

## Links
- Related: ADR 0011, 0012.
