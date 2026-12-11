# 0006 - Queue priority and 7-second claim window

**Status:** accepted
**Date:** 2026-12-11
**Spec:** plan.md
**Deciders:** José Martínez

## Context
In the first demo (ADR 0005), holding the PTT key was both "ask for the floor" and "talk", so
a user had to keep Space pressed just to wait in the queue.

## Decision
- **PTT key (Space / hold button) is only for talking.** Key-up ends the holder's turn.
- **"Request the floor" button** puts the user in the FIFO queue (and "Leave the queue" removes them).
- **No queue, floor free:** the first person to press PTT takes it automatically.
- **Queue has priority:** while someone holds the floor or is pending, PTT from anyone else is
  denied (`denied`, sent only to that user); they must use the queue button.
- **Claim window:** when the floor passes to the next in the queue they become `pending` and have
  7 s (`PTT_CLAIM_LIMIT`) to press PTT. If they do not, they are `skipped` and the next is assigned.
  Taking it gives a full turn (`PTT_TURN_LIMIT`, default 60 s).
- Protocol changes (supersedes the message part of ADR 0005): client sends `take | release |
  queue | cancel`; server events add `assigned`, `skipped`, `denied`; snapshots add `pending`.

## Consequences
- UI: while a queue exists the talk button reads "Waiting for the queue" so users know PTT will be denied.
- Waiting no longer requires holding a key; the queue is explicit and visible.
- A holder who lets go of PTT ends their turn (no pausing mid-turn). Revisit if users want to
  pause without losing the floor.
- A skipped user is dropped, not re-queued; they must request again.
- Requesting on an idle floor starts a claim window for that user (harmless, but the UI normally
  tells them to just press PTT).

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Space also queues (previous behavior) | One control | Must hold a key to wait | Rejected by the user |
| Auto-grant the floor to the next in queue | No claim step | Mic opens on someone not ready | User wants an explicit 7 s claim |

## Links
- Supersedes: protocol part of 0005; queue behavior of 0001
- Related: 0001, 0005
