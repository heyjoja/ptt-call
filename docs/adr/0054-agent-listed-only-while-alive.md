# 0054 - A voice agent is listed only while it is really there and alive

- Status: accepted
- Date: 2026-12-13

## Context
ADR 0052 listed Aimee from the moment the meeting was created, so her tile showed even when the agent had not loaded
yet or was hung (a live participant whose session had closed). The owner's rules: only moderators invoke her (ADR 0053),
and a hung or not-yet-loaded Aimee must not appear in the call.

## Decision
- `Room.reserved` holds the agent's name (nobody may join under it); `Room.guests`, the tile, starts empty.
- The agent publishes a participant attribute `ptt.beat`, a counter that goes up every 5 s while its session works
  (`agent/src/agent.py`); a hung process, a closed session or a missing worker stops it.
- Every 3 s the room asks LiveKit for the agent participants (`Gate.list_agents`) and `RoomAudio.agents()` keeps those whose
  heartbeat changed in the last 15 s, measured on the server's own clock. The guests are that set (restricted to the reserved
  names); when it changes everybody gets a snapshot. If LiveKit cannot be asked, the list stays as it was.
- Moderators-only is unchanged and lives in the agent: she hears only participants whose `role` is moderator (ADR 0053).

## Consequences
- Aimee's tile appears a few seconds after the meeting is created (about 7 s measured), and goes within about 3 s of her
  leaving; a hung one goes after up to 15 s.
- One LiveKit call per meeting with an agent every 3 s.
- An agent version without the heartbeat is never listed: deploy the agent before the server.

## Links
- Amends: ADR 0052 (the tile is no longer just an invitation). Related: ADR 0053.
