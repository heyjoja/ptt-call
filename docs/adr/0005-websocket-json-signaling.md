# 0005 - WebSocket + JSON signaling, in-memory rooms

**Status:** accepted
**Date:** 2026-12-11
**Spec:** plan.md (milestone 2)
**Deciders:** José Martínez

## Context
Clients need real-time floor state (who speaks, queue, countdown) and a way to request or
release the floor (ADR 0001).

## Decision
- One WebSocket per user: `/ws/{room}?user={name}`; room and user match `^[A-Za-z0-9_-]{1,32}$`.
- Client -> server: `{"type": "request" | "release"}`, validated with Pydantic; anything else
  gets `{"type": "error"}` and the connection stays open.
- Server -> clients: `state` on join, then `granted | queued | released | expired | dequeued`,
  each carrying `user`, `holder`, `queue`, `remaining` (clients render from the snapshot).
- Duplicate name in a room: closed with code 4409. Disconnect = release.
- Rooms live in memory in a single process; a 0.5 s ticker enforces turn expiry.
  Turn limit comes from `PTT_TURN_LIMIT` (default 60 s).

## Consequences
- Simple and testable (`Room` is transport-agnostic; time is injected).
- No auth yet: names are self-declared. Needs a join token before real use.
- Single process only; scaling out needs shared state (e.g. Redis) — new ADR when needed.
- Clients count down locally from `remaining`; the server stays the authority.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| HTTP polling | Trivial | Latency, load | Floor needs instant updates |
| Send only events, client derives state | Smaller messages | Late joiners/missed events desync | Snapshot per event is simpler |

## Links
- Supersedes: N/A
- Related: 0001, 0003, 0004
- User names are not limited to `[A-Za-z0-9_-]` any more, and refusals carry a close code with a reason: ADR 0018.
- Reconnection (`session=1`, `resume`, the `session` and `resumed` messages, close codes 4411/4412): ADR 0017.
- Joining now requires an existing meeting created via `POST /meetings` (ADR 0010).
- Message part superseded by: 0006 (take/release/queue/cancel, assigned/skipped/denied, pending)
