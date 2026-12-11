# 0008 - Holder heartbeat

**Status:** accepted
**Date:** 2026-12-11
**Spec:** plan.md (Part 1 edge cases, milestone 5)
**Deciders:** José Martínez

## Context
The floor is released on PTT key-up. If key-up never reaches the server (silent connection
drop, phone loses signal, window loses focus, frozen tab), the holder keeps the floor until
the 60 s turn limit and blocks everyone.

## Decision
- While PTT is physically pressed, the client sends `{"type": "beat"}` every 1 s.
- The server records the last beat of the holder. If none arrives for `PTT_BEAT_LIMIT`
  (default 3 s) the holder gets `lost`, the floor is released and the next in the queue is
  assigned (same path as a normal release).
- A beat never extends the turn limit; `expired` still wins at 60 s.
- Beats from anyone but the holder are ignored. A new holder starts with a fresh beat.
- The page also releases on window `blur`, so a lost key-up is fixed client-side when possible.
- The server ticker (0.5 s) detects the timeout, so worst-case detection is ~3.5 s.

## Consequences
- A dead holder blocks the room for at most ~3.5 s instead of up to 60 s.
- Flaky networks can lose a turn if >3 s of beats are dropped; tune `PTT_BEAT_LIMIT`.
- Queued/pending users are not beat-monitored: a pending user is skipped after 7 s anyway,
  and uvicorn's own WebSocket ping removes dead sockets eventually.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Rely on WebSocket close | No protocol change | Half-open sockets take tens of seconds | Too slow for a live call |
| Beat always (not only while pressed) | Simpler client | Does not catch a lost key-up | Defeats the purpose |
| Shorter turn limit only | No code | Hurts legitimate long turns | Treats the symptom |

## Links
- Supersedes: N/A
- Related: 0001, 0006, 0007
