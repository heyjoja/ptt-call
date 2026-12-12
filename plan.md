# Plan — ptt-call

**Status:** the demo works end to end (floor control, moderation, audio through LiveKit, shareable link,
meetings that close themselves). Next: hardening and production readiness. ADRs 0001-0015 and 0017-0021 accepted, 0016 proposed.
**Date:** 2026-12-12
**Verification today:** 261 unit tests (100% line coverage), 59 real-browser E2E flows (Chrome + a real LiveKit server).

## Problem
In organizational calls and meetings, two things waste time:
1. One person talks for too long.
2. People interrupt and talk over each other (double-talk).

Formula 1 team radio solves the second one by design: while one person transmits, the channel
is locked and nobody else can transmit. We want the same for meetings.

## Goal
A call where **only one person can speak at a time**, enforced by the system (not by etiquette),
with a visible limit on how long a turn lasts.

## Core idea: floor control
The server owns a single "floor" (the talk token) per room. The lock is enforced
**server-side**: a client that ignores the UI still cannot talk over someone.

- **Take:** the user holds PTT (Space or the on-screen button) -> client sends `take`.
  Floor free and nobody queued -> granted immediately to the first to press.
- **Busy:** `take` is denied (only to that user). To wait, the user presses "Request the floor"
  (`queue`) and joins the FIFO queue. The queue has priority over pressing PTT.
- **Assign:** when the floor frees, the next in the queue becomes `pending` and has 7 s to press
  PTT; otherwise they are skipped and the next is assigned (ADR 0006).
- **Release:** PTT up, turn limit reached, heartbeat lost, or disconnect -> floor freed and handed
  to the next in the queue.
- Audio from a non-holder is never forwarded (enforced at the SFU, Part 2).

## Part 1 — PTT control layer  [DONE for the demo]
- **State machine** (`floor.py`, `moderated_floor.py`): `idle -> pending(user, claim deadline) -> holder(user,
  turn deadline) -> idle | next`, a FIFO queue, and the moderator powers: cut, give, move, remove, change
  limits (ADR 0001, 0006, 0010).
- **Meetings:** `POST /meetings` returns a code and a secret creator token; the shareable link is
  `/m/<code>` (ADR 0013). A meeting ends with the main moderator's End button, or after `PTT_EMPTY_LIMIT`
  seconds empty (120 by default), which also deletes its LiveKit room (ADR 0014).
- **Roles:** the creator is the main moderator and appoints others; roles belong to the live connection
  (ADR 0010).
- **Signaling:** `/ws/{code}?user={name}[&token=..][&session=1][&resume=..]` (ADR 0005, 0006, 0007). Client -> server:
  `take | release | queue | cancel | beat | appoint | revoke | cut | give | move | remove | limits | end`.
  Server -> clients: `joined | left | role | forbidden | cut | moved | limits | ended | granted | queued |
  assigned | denied | released | expired | skipped | lost | dequeued | resumed | audio | session`, each (except `audio`) with a
  snapshot: `holder`, `pending`, `queue`, `remaining`, `members`, `roles`, `limits`.
- **Limits** (env defaults for API-made meetings; **chosen in the form that "Create a meeting" reveals, starting at 60 s / 7 s, and shown to everyone**, ADR 0021): `PTT_TURN_LIMIT` 60 s, `PTT_CLAIM_LIMIT` 7 s,
  `PTT_BEAT_LIMIT` 3 s, `PTT_EMPTY_LIMIT` 120 s, `PTT_GRACE_LIMIT` 15 s.
- **Edge cases handled:** holder disconnects, lost key-up (heartbeat, ADR 0008, plus window blur),
  simultaneous presses (one winner), duplicate names, malformed messages, joins to unknown or ended meetings.
- **Client (demo page, ES modules in `static/`, no build step), restyled after the reference design (ADR 0020):**
  lobby (name first, the rules for a new meeting, then Create a meeting, which also joins you as moderator, or join with a code) and meeting views; a stage showing who has the floor, participant tiles with avatars and
  role badges, a control bar (request the floor, hold to talk, End meeting), a floor-queue panel with the
  a Meeting rules card, a moderator panel (take the floor away), a Share meeting link button, and Poppins vendored. Responsive down to phone width.
- **Reconnection (ADR 0017):** a refresh or a dropped connection keeps role and queue place for the grace
  period (`PTT_GRACE_LIMIT`, 15 s); the page reconnects by itself and rejoins on reload.
- **Names (ADR 0018):** real names with spaces and accents in any script (1-32 characters); every refusal is a
  WebSocket close with a code and a reason (4400 invalid name, 4404, 4403, 4412, 4409, 4410, 4411).
- **Known gaps:** identity is a self-declared name, so lookalike characters can imitate someone (the resume token is a bearer secret in the query string);
  closing a tab leaves the person listed until the grace period ends; the main role cannot be handed over; no per-meeting limits at creation.

## Part 2 — Audio (media layer)  [DONE for the demo]
- WebRTC through an existing SFU, LiveKit (ADR 0002); LiveKit Cloud for the shared demo, a local server for
  development and E2E (ADR 0012).
- **The lock lives in the SFU** (ADR 0011): everyone joins listen-only; the server grants publish permission to
  the floor holder only, revoking the previous one first and before announcing the floor event. Verified in real
  Chrome, including a listener and a cut speaker forcing a publish.
- **Audio budget** (ADR 0015): mono Opus capped at `PTT_AUDIO_BITRATE` (16 kbps), no RED, DTX on: ~12 kbps of
  payload per listener (11.5 measured through Cloud), down from ~75. Guarded by an E2E test.
- **Talk cue and tail (ADR 0019):** after the floor is granted the button says "Wait..." until the microphone is
  published plus 300 ms, then "Speak now" (~650 ms normally, ~970 ms the first turn, measured through Cloud);
  after letting go the floor and microphone stay 600 ms ("Finishing..."), and pressing again cancels the release.
- **Not measured:** real speech, DTX savings, quality beyond one informal listen, wire overhead (estimated
  +20 kbps from 20 ms packets), packet loss, mobile networks, latency.
- **Remaining:** LiveKit webhooks instead of retrying (bounded calls and a cooldown are done, ADR 0016), token refresh for meetings over an hour,
  ask for the microphone before the first turn, longer packet time, optional "roger" tone.

## Milestones (each starts with failing tests, per TDD)
1. **Floor state machine** — DONE 2026-12-11.
2. **Signaling server** — DONE 2026-12-11 (ADR 0005).
3. **Audio** — DONE 2026-12-11/12 (ADR 0011, 0015).
4. **Client UI** — DONE as a demo (plain JS modules). A proper design and a framework decision wait until the UI grows.
5. **Hardening** — IN PROGRESS: heartbeat done (ADR 0008). Server reliability (ADR 0016 P0) done: supervised loop,
   bounded LiveKit calls, slow-client isolation, unique codes. Reconnection with a resume token done (ADR 0017). Next: load test
   with ~50 listeners.
6. **Production readiness** — NOT STARTED: CI, container, hosting with TLS, health check, observability,
   access control (ADR 0016).

## Decisions
- PTT only talks; a "Request the floor" button queues; the queue beats pressing PTT; a user assigned from the
  queue has 7 s to take the turn (ADR 0006).
- The creator is always the main moderator and appoints others; moderators can cut, give, reorder and adjust
  limits; only the main moderator can end the meeting (ADR 0010, 0014).
- Server in Python with FastAPI (ADR 0003); web only (ADR 0004); audio through LiveKit, which we do not
  rebuild (ADR 0002, 0011); LiveKit Cloud for the shared demo (ADR 0012).
- The meeting code lives in the address bar; the creator token never does (ADR 0013).
- Voice at 16 kbps (ADR 0015).
- Client stack for the demo: plain ES modules plus the vendored `livekit-client`; revisit when the UI grows.

## Open questions
- Can the main moderator hand over the role, and what happens if they disconnect?
- Appointed moderators: any time or only at creation?
- Do we need recording or transcription (it changes the media topology)?
- Access model: public links, a passcode per meeting, or accounts?
- Target scale: how many concurrent meetings and participants per meeting? (decides whether one instance is enough)
- Where does it run for real (hosting, region, budget)?

## Technology backlog (ADR 0016, proposed)
Findings marked *verified* come from reading the code; *hypothesis* means not reproduced.
- **P0, small and important (DONE 2026-12-12, ADR 0016, verified with 11 deliberate breakages):** (1) supervise the server ticker, which has no exception handling, so one error
  silently stops turn expiry and the idle monitor for every room (*verified*); (2) bound and isolate LiveKit
  calls, which run inside the global tick with a 10 s SDK timeout (*verified*); (3) isolate slow clients with a
  bounded outbound queue (*hypothesis*); (4) refuse a duplicate meeting code (*verified*, negligible odds).
- **P1, product:** (5) reconnection with a resume token (DONE 2026-12-12, ADR 0017); (6) identity and access: signed join tokens, WebSocket
  Origin check, rate limit on creating meetings; (7) LiveKit webhooks instead of guessing, token refresh,
  microphone permission before the first turn.
- **P2, production:** (8) CI, container, hosting, health check; (9) logs, metrics, error tracking; (10) typed
  protocol: Pydantic models for server messages and generated TypeScript types.
- **P3, scale and quality:** (11) more than one instance (sticky routing by code first), snapshot deltas;
  (12) automated mutation testing, cross-browser and mobile E2E, packet-loss and load tests; (13) audio: packet
  time, listening tests on phones, iOS Safari; (14) TypeScript and a light framework when the UI outgrows modules.
- **Keeping:** Python and FastAPI, LiveKit as the SFU, in-memory state on a single instance until the target scale
  says otherwise, plain JS for the demo.

## Out of scope (for now)
Video, screen sharing, chat, recording, accounts beyond a meeting join token.
