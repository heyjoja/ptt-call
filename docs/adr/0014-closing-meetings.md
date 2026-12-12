# 0014 - Closing meetings: an idle monitor and an End meeting button

**Status:** accepted
**Date:** 2026-12-12
**Spec:** plan.md (Part 1 and Part 2)
**Deciders:** José Martínez

## Context
A meeting, its creator token and its LiveKit room lived forever once created (a `shortcut:` from
ADR 0010). Nothing watched an empty room, and nobody could end a call on purpose.

## Decision
- **Idle monitor.** The hub's tick (the same 0.5 s loop that expires turns) closes a meeting
  that has stayed empty for `PTT_EMPTY_LIMIT` seconds (default 120, a grace period for page
  refreshes and reconnects). The clock starts when the last person leaves, and at creation for
  a meeting nobody has joined yet; anyone joining cancels it.
- **Closing a meeting** means: delete its LiveKit room (`DeleteRoom`, which also kicks anyone
  still in it), forget the meeting and its creator token. Its link then says "meeting not found".
- **End meeting button.** Only the **main moderator** sees it (an appointed moderator does
  not), and the page asks for confirmation. It sends `{"type": "end"}`. The server marks the
  room ended first (so nobody can join while it is announced), broadcasts `ended` to everyone,
  and closes every connection with code 4410; the next tick (at most 0.5 s later) closes the
  LiveKit room and forgets the meeting. Anyone else sending `end` gets a private `forbidden`.
- A failure deleting the LiveKit room is logged in one line and swallowed: LiveKit also removes
  emptied rooms on its own, just later.

## Consequences
- No more meetings or rooms kept forever: the in-memory registry cleans itself.
- A shared link dies when the meeting ends or expires; the creator makes a new one.
- A person whose connection died silently still counts as present until the socket closes, so
  a meeting can outlive its last real participant a little (the heartbeat only watches the
  speaker, ADR 0008).
- The server's close is announced with `WebSocketDisconnected` on the server side too; the
  connection handler treats it like a normal disconnect.
- Verified against a real LiveKit server: with the delete disabled, the two E2E flows fail
  (LiveKit alone needs about 20 s to drop an emptied room; the tests wait 6 s and 12 s).
- Not done: a warning before auto-close (nobody is there to read it), reopening an ended
  meeting, and ending someone's meeting from outside it (no admin).

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Rely on LiveKit's own empty-room timeout | No code | Slow, does not touch our registry or links | We still need our own cleanup |
| Close the instant the last person leaves | Simple | A page refresh would kill the meeting | Needs a grace period |
| One timer task per meeting | Precise | More moving parts, cancellation bugs | The existing tick is enough |
| Any moderator may end it | Fewer clicks | An appointed moderator could destroy the call | Ending is the main moderator's power |

## Links
- Supersedes: the "memory forever" shortcut in ADR 0010's implementation notes
- Related: 0008, 0010, 0011, 0013
