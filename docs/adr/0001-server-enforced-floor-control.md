# 0001 - Server-enforced floor control (single speaker per room)

**Status:** accepted (moderator powers still open; not implemented)
**Date:** 2026-12-11
**Spec:** plan.md
**Deciders:** José Martínez

## Context
Meetings suffer from long monologues and people interrupting each other. F1 team radio avoids
overlap because only one party can transmit at a time.

## Decision
Each room has one floor (talk token) owned by the server. Users hold a PTT key to request it;
only the holder's audio is forwarded. The floor is released on key-up, turn-limit expiry, or
disconnect. A configurable maximum turn length is enforced by the server.

## Consequences
- Interruptions are impossible by construction, not by etiquette.
- Requires a central authority (server/SFU); pure P2P cannot enforce the lock.
- Heartbeat handling so a lost key-up does not hold the floor forever: done in ADR 0008.
- Decided (2026-12-11): when the floor is busy, requests go into a FIFO queue.
- Superseded by ADR 0010: the meeting creator is always the main moderator and appoints others. (Was: moderators exist only if defined when the call is created.) Moderator powers (take/reassign/skip floor) are still to be specified.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Client-side mute only (honor system) | Trivial | Bypassable, race conditions | Does not guarantee no overlap |
| Open mic + "raise hand" | Familiar | Still allows interruptions | Same problem as today |
| Moderator manually mutes | No new tech | Depends on a human, slow | Does not scale |

## Links
- Supersedes: N/A
- Related: 0002
- Refined by: 0006 (queue priority, 7 s claim window)
