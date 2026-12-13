# Plan — ptt-call

**Status:** the demo works end to end (floor control, moderation, audio through LiveKit, shareable link,
meetings that close themselves). Next: hardening and production readiness. ADRs 0001-0015, 0017-0024, 0026, 0028-0030 and 0032 accepted, 0016, 0025 and 0031 proposed.
**Date:** 2026-12-12
**Verification today:** 405 unit tests (100% line coverage), 191 real-browser E2E flows (Chrome desktop and iPhone emulation + a real LiveKit server). **Never yet on a real phone's browsers other than the owner's.**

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
  `take | release | queue | cancel | beat | ping | duplex | appoint | revoke | cut | give | move | remove | limits | end`.
  Server -> clients: `joined | left | role | forbidden | cut | moved | limits | ended | granted | queued |
  assigned | denied | released | expired | skipped | lost | dequeued | resumed | audio | session | pong | duplex`, each (except `audio`) with a
  snapshot: `holder`, `pending`, `queue`, `remaining`, `members`, `roles`, `limits`.
- **Limits** (env defaults for API-made meetings; **chosen in the form that "Create a meeting" reveals, starting at 60 s / 7 s, and shown to everyone**, ADR 0021): `PTT_TURN_LIMIT` 60 s, `PTT_CLAIM_LIMIT` 7 s,
  `PTT_BEAT_LIMIT` 3 s, `PTT_EMPTY_LIMIT` 120 s, `PTT_GRACE_LIMIT` 15 s.
- **Edge cases handled:** holder disconnects, lost key-up (heartbeat, ADR 0008, plus window blur),
  simultaneous presses (one winner), duplicate names, malformed messages, joins to unknown or ended meetings.
- **Client (demo page, ES modules in `static/`, no build step), restyled after the reference design (ADR 0020):**
  lobby (name first, the rules for a new meeting, then Create a meeting, which also joins you as moderator, or join with a code) and meeting views; a stage showing who has the floor, participant tiles with avatars and
  role badges, a control bar (request the floor, hold to talk, End meeting), a floor-queue panel with the
  a Meeting rules card, a moderator panel (take the floor away), a Share meeting link button, and Poppins vendored. Request the floor is a raised-hand icon; a short radio sound plays on every join (ADR 0022). **Fits the window at any zoom, no page scroll (ADR 0029).** **Phone layout (ADR 0023):** talk bar fixed at the bottom, tabs for queue and rules, one-row header.
- **Reconnection (ADR 0017):** a refresh or a dropped connection keeps role and queue place for the grace
  period (`PTT_GRACE_LIMIT`, 15 s); the page reconnects by itself and rejoins on reload.
- **Names (ADR 0018):** real names with spaces and accents in any script (1-32 characters); every refusal is a
  WebSocket close with a code and a reason (4400 invalid name, 4404, 4403, 4412, 4409, 4410, 4411).
- **Open-microphone switch (ADR 0028):** a moderator opens the conversation; the floor is suspended and everyone may publish in LiveKit until it is closed. Not measured: bandwidth with several open microphones, echo between people in the same room.
- **Phone reliability (ADR 0024):** cancelled touches and a hidden page release the floor; `ping`/`pong` every 5 s (and on unlock) reconnects a silent socket within ~8 s. The silent-socket cause is a hypothesis.
- **Known gaps:** identity is a self-declared name, so lookalike characters can imitate someone (the resume token is a bearer secret in the query string);
  closing a tab leaves the person listed until the grace period ends; the main role cannot be handed over; no per-meeting limits at creation.

- **Saved meetings (ADR 0030):** `data/<code>/chat.sqlite` per meeting (config, people, raised hands); a restart or idle drop loads the meeting back and people return as "reconnecting", getting roles back only with their token. Not done: cleanup of old folders, encryption, a retention policy, chat messages, several instances.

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
   bounded LiveKit calls, slow-client isolation, unique codes. Reconnection with a resume token done (ADR 0017). Next: the phone P1 items above (Leave button, real-phone checklist), then a load test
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
- Is healthcare a target? `doctor.md` (ADR 0027, proposed) says it is not usable with patients today; care-team conferences are the closer fit.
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

## Gaps found in the 2026-12-12 review (ADR 0025, proposed)
Every real bug so far (403 on names with spaces, first words lost, hung talk button) was found by a person on a phone,
never by the tests. The plan had phone work at P3; it moves up.
- **P0 — phone as a walkie-talkie (DONE 2026-12-12, ADR 0026; not yet tried on a real iPhone):** (a) *screen sleep*: a phone that locks stops listening; no Screen Wake Lock, no
  "keep the screen on" hint (verified: none in the code); (b) *iOS Safari audio*: no explicit audio unlock
  (`startAudio`) is wired, so remote audio may stay silent until a gesture (hypothesis, never tried on an iPhone);
  (c) *silent presses*: `send()` drops a message when the socket is not open, so a press can vanish with no cue
  (verified in `state.js`); the button should say "not connected" and vibrate.
- **P1 — product:** a **Leave** button (left out of ADR 0020, so people leave by closing the tab and stay listed for
  the grace period); main-moderator handover (open question below); a real-phone test pass (iOS Safari, Android
  Chrome, mobile data, wifi-to-data switch) written as a checklist.
- **P1 — exposure (new evidence 2026-12-12):** the creator and resume tokens appear in clear in the server log and the tunnel inspector, and one meeting costs ~192 KB of disk with no rate limit on creating them;
  earlier: the demo is public through a tunnel; there is no WebSocket Origin check, no rate limit on
  `POST /meetings`, and the resume token is logged in the query string (verified: none in `src/`).
- **P2 — quality of the safety net:** `Client.until` returns without failing on timeout; 14 E2E calls ignore its
  result, so some waits may prove nothing (one such check was found and fixed). Audit them.
- **Centre layout (ADR 0038):** one vertical scroll for the whole centre, no inner scroll boxes, no sideways scroll, nothing drawn over anything else, and the button bar outside the scrolling part (fixed on a phone).
- **Who is talking (ADR 0037):** a pulsing avatar in its own colour for everybody, measured on each device from audio already received (no bandwidth, checked: same 11.7 kbps and same messages); the muted hint blinks the button's icon in its own blue. Thresholds tuned with the fake microphone only.
- **Phones and entering (ADR 0036):** raised hand as an icon, the whole word "Waiting…", a loudspeaker/earpiece button on phones (not tried on a real phone), and an entering screen with `animation/loading.html` that always finishes a turn (`PTT_LOADING_ANIMATION=0` turns it off).
- **Languages (ADR 0035):** Spanish and English, chosen from the browser and changeable from the left bar, no library; `tests/test_i18n_files.py` keeps both files and the code in step. Not reviewed by a native speaker.
- **Talk button (ADR 0034):** instructions disappear after the first press, crossed/live microphone icon on blue/green, a red blink when talking with the microphone off (listens on the device only for returning people who already allowed the microphone), and End meeting lives in the left bar. Not verified: real speech, phones, battery, Firefox and Safari.
- **Signal icons (ADR 0032):** each person's signal is a green, amber or red icon for the whole room from one bit sent on change plus the 5 s heartbeat; thresholds 7.5 s and 12.5 s of silence, `PTT_SIGNAL_EVERY` to tune.
- **Slow networks (ADR 0031): items 1-4 and a tools-first progress bar are BUILT (first visit 53 KB, was 689 KB; stable at a 3.4 s round trip; tools download first on a slow link).** Still open: longer audio packets, a low-data profile, TURN over TCP 443, regional hosting, phone dial-in, brotli and hashed file names, and any test with packet loss or a real carrier. Earlier finding:
- **(done) P1 — slow networks, measured 2026-12-12:** first load is 689 KB uncompressed (116 s on 2G), and the 3 s liveness deadline makes the connection flap at a 3.4 s round trip. First four fixes are small: compression and caching, lazy `livekit-client`, adaptive timeouts, link-quality display. See `doctor.md`.
- **P1 — data (ADR 0030):** retention and deletion of `data/` (it grows and holds names), encryption at rest if used for health (`doctor.md`), a backup story.
- **P2 — production:** still no CI, container, health check or logs (milestone 6); `ngrok.sh` is development only.

## Whiteboard (ADR 0044-0046, built 2026-12-13)
The middle of the page is a shared whiteboard (pen, eraser, undo, mice with names), saved per meeting in `data/<code>/whiteboard.sqlite`; the people are circles in the right panel. The server is the single writer and fans out over the existing WebSocket; `sqlite-sync` and `sqlite-js` were rejected (ADR 0045). **Not built:** shapes, text, notes, pan/zoom, moderator "clear all", export, offline drawing. **Not verified:** a real phone (touch drawing, the Board tab), many people drawing at once, board size on a slow link.

## Out of scope (for now)
Video, screen sharing, chat, recording, accounts beyond a meeting join token.
