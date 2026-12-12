# Plan — ptt-call

**Status:** in progress (Part 1 mostly done; ADR 0001-0009 accepted)
**Date:** 2026-12-11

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

## Part 1 — PTT (control layer)  [mostly DONE]
- State machine per room (`floor.py`): `idle -> pending(user, claim deadline) -> holder(user,
  turn deadline) -> idle | next`, plus a FIFO queue.
- The shareable link is `/m/<code>`: the page puts the code in the address bar and opens prefilled from it (ADR 0013).
- Meetings are created with `POST /meetings` (code + secret creator token); WebSocket signaling
  `/ws/{code}?user={name}[&token=..]` (the token makes you the main moderator, ADR 0010). (ADR 0005, 0006, 0007). Client -> server:
  `take | release | queue | cancel | beat | appoint | revoke | cut | give | move | remove |
  limits | end`. Server -> clients: `joined | left | role | forbidden | cut | moved | limits | ended |
  granted | queued | assigned | denied | released | expired | skipped | lost | dequeued`, each with
  a snapshot (`holder`, `pending`, `queue`, `remaining`, `members`, `roles`, `limits`).
- Limits, global via env: `PTT_TURN_LIMIT` (60 s), `PTT_CLAIM_LIMIT` (7 s), `PTT_BEAT_LIMIT` (3 s).
  The page shows a countdown; the server revokes at expiry.
- Client (demo page, ES modules in `static/`): hold-to-talk key + button, "Request the floor"
  button, queue and connected lists, status messages, moderator panel and per-person controls. Key events only fire while the tab is focused.
- Meetings close themselves: the main moderator can end one (button, confirmation), and an empty
  one is closed after `PTT_EMPTY_LIMIT` seconds (120 by default), deleting its LiveKit room and
  forgetting its link and creator token (ADR 0014).
- Edge cases handled: holder disconnects, lost key-up (heartbeat, ADR 0008, plus window blur),
  simultaneous presses (one winner, `tests/test_race.py`), duplicate names, bad messages.
- **Remaining in Part 1:** turn/claim limits per room, and moderators (creator = main moderator,
  appoints others, ADR 0010; all 4 slices done: Create meeting, creator secret, roles, appoint/revoke, the powers in
  `moderated_floor.py`, their authorized server messages (`moderation.py`) and the page controls); mic gating on the granted turn
  arrives with Part 2.

## Part 2 — Audio (media layer)  [spike DONE, ADR 0011]
- Transport: WebRTC (low latency, NAT traversal, built-in echo cancellation/noise suppression).
- Codec: Opus, mono voice profile, ~24-32 kbps.
- Topology: SFU, not P2P mesh. The SFU is also the natural enforcement point: it drops audio
  packets from anyone who does not hold the floor.
- Use an existing SFU (LiveKit) and add only the floor-control service on top (Python),
  instead of writing media routing ourselves. See ADR 0002.
- Radio feel (optional, later): short "roger" tone on grant/release.
- **Done (milestone 3):** listen-only LiveKit tokens sent on join; the server grants publish
  permission to the floor holder only (revoking the previous one first, before announcing the
  floor event); the page publishes the microphone only while it holds the floor and mutes at once
  on key-up. Verified in real Chrome against a real `livekit-server`, including a listener and a cut
  speaker forcing a publish. Off unless `LIVEKIT_*` is set.
- **Audio budget (ADR 0015):** mono Opus capped at `PTT_AUDIO_BITRATE` (16 kbps), no RED, DTX on:
  ~12 kbps of payload per listener, down from ~75; guarded by an E2E bandwidth test. Not measured:
  real speech, DTX savings, quality beyond one informal listen (16 kbps judged good), wire overhead (estimated +20 kbps from 20 ms packets).
- **Remaining:** retry/reconcile when a permission change fails, token refresh for meetings over
  an hour, ask for the microphone permission before the first turn, measure latency on real
  networks, phone access (needs LiveKit Cloud or the same network, see ADR 0011), decide
  self-hosted vs. Cloud (decided: Cloud for the shared demo, ADR 0012).

## Milestones (each starts with failing tests, per TDD)
1. **Floor state machine (DONE 2026-12-11, `src/ptt_call/floor.py`)** — pure logic, no network. Tests: grant, deny, release, expiry,
   disconnect, race.
2. **Signaling server (DONE 2026-12-11, `server.py`, `room.py`, `hub.py`, ADR 0005; demo page at `/`, no audio)** — WebSocket events wrapping the state machine.
3. **Audio spike (DONE 2026-12-11, ADR 0011)** — two clients, one room, audio flows only for the floor holder.
4. **Client UI** — PTT button/hotkey, speaker indicator, countdown, queue. (Basic version exists in the demo page, ADR 0009 E2E; real UI to design.)
5. **Hardening** — reconnects, (heartbeat DONE 2026-12-11, ADR 0008), load test on one room with ~50 listeners.

## Decisions
- PTT is only for talking; a "Request the floor" button queues; queue beats pressing PTT; a user assigned from the queue has 7 s to take the turn, else skipped (ADR 0006).
- Busy floor -> requests are queued (FIFO).
- Moderator powers: take the floor away, give it to someone, manage the queue, adjust turn/claim limits; creation via a "Create meeting" button with a secret creator token (ADR 0010).
- The meeting creator is always the main moderator and can appoint other moderators (ADR 0010); it replaces the earlier "moderators only if defined at call start".
- Server language: Python (ADR 0003, accepted).
- Platform: web only (browser client, no desktop/mobile apps).
- Audio: use an existing SFU, LiveKit (ADR 0002, accepted); we do not build one.

## Open questions
- Moderators appointed any time or only at creation? Can the main moderator hand over the role, and what if they disconnect?
- Web client stack (framework, or plain JS + LiveKit JS SDK)?
- Do we need recording/transcription (affects media topology)?

## Out of scope (for now)
Video, screen sharing, chat, auth/accounts beyond a room join token.
