# 0016 - Technology review: proposed improvements

**Status:** proposed
**Date:** 2026-12-12
**Spec:** plan.md (Technology backlog, milestones 5 and 6)
**Deciders:** José Martínez

## Context
After the demo worked end to end (floor control, moderation, audio, link, closing), we reviewed
the code for what limits it from becoming a product. "Verified" means confirmed by reading the code;
"hypothesis" means a risk that was not reproduced.

## Findings
| # | Finding | Evidence | Size |
|---|---------|----------|------|
| 1 | The server ticker has no exception handling: one error ends the task silently, and turn expiry, claim windows, heartbeat loss and the idle monitor stop for every room | verified: `_ticker` is a bare `while True` | S |
| 2 | LiveKit calls run inside `Room.broadcast`, which runs inside the global `Hub.tick`; the SDK timeout is 10 s, so a slow LiveKit delays announcements and every room's timers | verified | S-M |
| 3 | `Members.deliver` awaits each client in turn, so a stalled client could delay the rest | hypothesis (not reproduced) | M |
| 4 | `Hub.create` does not check for an existing code (48-bit random: negligible, but it would overwrite a meeting) | verified | S |
| 5 | No reconnection: a refresh re-joins as a participant, appointed roles are lost, and a quick re-join can hit "name already taken" | verified | M |
| 6 | Identity is a self-declared name; no Origin check on the WebSocket; `POST /meetings` has no rate limit; the demo is public through a tunnel | verified | M |
| 7 | Permission grants are retried on every tick instead of reacting to LiveKit events; tokens last 1 hour; the browser asks for the microphone at the first turn | verified | M |
| 8 | No CI, container, hosting, health check, logs, metrics or error tracking | verified: none exist | M-L |
| 9 | Server messages are plain dicts and the protocol is documented by hand | verified | M |
| 10 | State is in one process, so a restart ends all meetings and a second instance is impossible; every event sends a full snapshot (O(n^2) per room) | verified; matters only above the target scale | L |
| 11 | Manual mutation checks found tests that passed without the code doing its job: the E2E checks that LiveKit rooms close passed because LiveKit cleans up on its own, and the first live Cloud check was inconclusive; line coverage (100 %) cannot see this | verified | M |

## Proposed order
1. **P0 (1-4):** supervise the ticker, bound and isolate LiveKit calls with timeouts and per-room tasks, isolate slow
   clients, refuse duplicate codes. Each starts with a failing test (e.g. make `tick` raise once and assert expiry
   continues; make LiveKit hang and assert other rooms keep their timers).
2. **P1 (5-7):** reconnection with a resume token, signed join tokens plus an Origin check and a rate limit,
   LiveKit webhooks and token refresh.
3. **P2 (8-9):** CI (lint, types, unit; E2E with Chrome and a LiveKit server), container, hosting with TLS, health
   check, structured logs and metrics, typed protocol with generated TypeScript types.
4. **P3 (10-11 and audio):** more than one instance (sticky routing by meeting code before any shared store),
   deltas instead of snapshots, automated mutation testing, cross-browser and mobile E2E, packet-loss and load
   tests, longer packet time, listening tests on phones.

## Progress
**P0 (findings 1-4) implemented 2026-12-12**, each starting from a failing test:
- **Ticker (1):** `Hub.tick` advances rooms concurrently, each with its own try/except and a time budget
  (`tick_budget`, 5 s), logging a failing streak once; `_ticker` also catches anything else and keeps going.
- **LiveKit (2):** every call is bounded (`RoomAudio.call_timeout`, 2 s, instead of the SDK's 10) and repeated
  failures start a cooldown during which LiveKit is left alone, so a sick LiveKit costs a couple of timeouts
  instead of one per event (first 1 failure and 5 s, retuned to 2 failures in a row and 3 s in ADR 0019 after a
  single Cloud timeout silenced several turns). "Participant not found" is not an outage: it is retried at the next change
  without a cooldown, and counts as done when revoking someone who already left. A failed revoke is now retried,
  and the next speaker is granted only after it worked (this closes a gap of ADR 0011).
- **Slow clients (3):** `Members.deliver` sends to everyone concurrently, and the WebSocket sender
  (`transport.py`) disconnects a client that cannot take a message within 2 s (code 4408).
- **Codes (4):** `Hub.create` draws again until the code is free.
- **Verification:** 11 deliberate breakages, one per mechanism (including three that make a test hang), are all
  caught; the E2E suite (34 flows) still passes.
- **Limits, stated plainly:** finding 3 was never reproduced, so its fix is preventive. A stalled client can still
  delay one event by up to 2 s before it is dropped (a per-connection outbox would remove that, and is bigger).
  During a LiveKit outage a speaker can be announced without sound for up to the cooldown, while the floor itself
  keeps working. None of this was tried against a real LiveKit outage.

## Keeping
Python and FastAPI (asyncio fits a WebSocket service and the tests are fast), LiveKit as the SFU and the publish
permission as the lock, in-memory state on one instance until the target scale says otherwise, and plain ES modules
for the demo until the UI outgrows them.

## Consequences
- Nothing here is implemented yet; accepting an item means writing its own ADR or updating the relevant one.
- The order assumes a small first audience; a different target scale (open question in plan.md) would move items 10
  and 8 up.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Rewrite the server in Go or Rust | Predictable latency, one binary | Throws away a tested codebase; the load is WebSocket fan-out, and LiveKit carries the media | No measured need |
| Add Redis now | Multiple instances | Extra moving part before it is needed | Sticky routing by code is simpler first |
| Move to a frontend framework now | Structure for a bigger UI | Build step and churn for a small page | Revisit when the UI grows |

## Links
- Supersedes: N/A
- Related: 0003, 0008, 0010, 0011, 0014
