# 0007 - Presence: member list in every message

**Status:** accepted
**Date:** 2026-12-11
**Spec:** plan.md
**Deciders:** José Martínez

## Context
Users could not see who else was in the room. The first message on join was a `state` snapshot
sent only to the joiner, so nobody else learned about new arrivals or departures.

## Decision
- Every server message is an event plus a full snapshot, and the snapshot now includes
  `members` (sorted names of everyone connected to the room).
- New events `joined` and `left`, broadcast to the whole room. `joined` replaces the old
  joiner-only `state` message (supersedes that part of ADR 0005).
- The demo page shows "Connected (N)" with each person's status (speaking, taking the turn, waiting).
- The disconnect cleanup in the WebSocket handler runs under `asyncio.shield`, so a cancelled
  handler can never leave a disconnected user holding the floor.

## Consequences
- Late joiners and everyone else always render from the latest snapshot; no client-side merging.
- Messages grow with room size (names only); fine for tens of people, revisit for hundreds.
- Names are self-declared (no auth yet), so the list is not trustworthy identity.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Separate `presence` message type | Smaller floor messages | Two things to keep in sync | Snapshot-per-event is simpler |
| Client polls `/rooms/{id}` | Stateless | Latency, extra endpoint | We already push over WebSocket |

## Links
- Supersedes: `state` message of 0005
- Related: 0005, 0006
