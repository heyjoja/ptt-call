# Consciousness

The living memory and self-awareness of this project. Agents and humans read it before
working; update it whenever understanding changes.

## Purpose
Organizations lose time in calls because one person talks too long and people interrupt each other. ptt-call applies the F1 team-radio model: only one person can transmit at a time, enforced by the system, with a limited turn length.

## Principles
- Smallest change that fully solves the problem.
- Decisions are recorded as ADRs in `docs/adr/`.
- Tests first; nothing ships without a test that failed first.

## Current state
Planning. `plan.md` drafted; ADR 0001 (floor control) is proposed; 0002 (WebRTC/LiveKit/Opus) and 0003 (Python) are accepted. Milestones 1-2 done (WebSocket server + audio-less demo page, ADR 0005). Milestone 1: pure floor state machine in `src/ptt_call/floor.py` (11 tests, 100% coverage). Moderator powers are not implemented yet.

## Open questions
- Web client stack?
- LiveKit self-hosted or LiveKit Cloud?

## Log
- 2026-12-11 — Scaffolded `AGENTS.md`, `.claude/CLAUDE.md`, `consciousness.md`, `docs/adr/`.
- 2026-12-11 — Problem defined (interruptions and long turns). Drafted `plan.md`, ADR 0001, ADR 0002.
- 2026-12-11 — Decided: busy floor uses a FIFO queue; moderators only if set at call creation. Proposed Python for the server (ADR 0003).
- 2026-12-11 — Accepted: use an existing SFU (LiveKit) and Python for the server (ADR 0002, 0003).
- 2026-12-11 — Decided: web only.
- 2026-12-11 — Milestone 1 complete: `Floor` (request/release/tick, FIFO queue, turn expiry). Time is injected (`now`), so it is deterministic. Disconnect = `release`.
- 2026-12-11 — Milestone 2 complete: FastAPI WebSocket signaling, rooms in memory, 0.5 s expiry ticker, demo page at `/` (no audio). Known gap: no auth, single process. Demo page not yet checked in a real browser.
- 2026-12-11 — Tested on a phone via ngrok. Reworked the floor (ADR 0006): PTT only talks, explicit queue button, queue priority, 7 s claim window, `denied/assigned/skipped` events.
- 2026-12-11 — Presence added (ADR 0007): connected-people list, `joined`/`left` events. Found that a cancelled disconnect handler dropped broadcasts; fixed with `asyncio.shield`.
- 2026-12-11 — Ticker now covered by a real-time test (100% coverage). Holder heartbeat added (ADR 0008): `beat` every 1 s while PTT pressed, `lost` after 3 s without. Remaining hardening: reconnects, load test.
- 2026-12-11 — First real-browser validation (Chrome via Playwright, desktop + iPhone-size): found and fixed a duplicate-id bug that hid the queue list. Lesson: server tests cannot catch UI wiring bugs.
- 2026-12-11 — Browser validation turned into a permanent E2E suite (ADR 0009). Verified it catches the duplicate-id bug by re-introducing it.
- 2026-12-11 — Part 1 reviewed: plan.md updated, ADR 0001 accepted, race tests added. Remaining in Part 1: per-room limits and moderators (waiting on the moderator-powers decision).
- 2026-12-11 — Split oversized test files by topic (quality gate: max 10 functions per file). Shared builders live in `tests/floor_support.py` and `tests/room_support.py`.
- 2026-12-11 — Decided (ADR 0010): the meeting creator is always the main moderator and can appoint other moderators. Open: moderator powers, explicit create-meeting step, appointing rules.
- 2026-12-11 — Moderator powers decided: take the floor away, give it, manage the queue, adjust turn/claim limits. Meetings are created with a "Create meeting" button + secret creator token (ADR 0010). Next: implement.
- 2026-12-11 — Slice 1 of moderation done (ADR 0010): `POST /meetings`, creator token => main moderator, appoint/revoke, roles in every snapshot, page shows roles. Next: slice 2 (moderator powers in the Floor state machine).
- 2026-12-11 — Slice 2 done (ADR 0010): `ModeratedFloor` (cut, give, move, remove, set_limits) as pure logic. `give` still requires the 7 s claim; limits apply to future turns. Next: slice 3 (server messages + authorization).
- 2026-12-11 — Slice 3 done (ADR 0010): moderation messages with role-based authorization, per-meeting limits in snapshots. Remaining: slice 4 (UI controls: appoint/revoke, cut/give, queue management, limits) and E2E for them.
- 2026-12-11 — Slice 4 done (ADR 0010): moderator controls on the page, JS split into modules, 18 E2E flows. Part 1 (PTT control layer) is complete except hardening (reconnects, load) and real audio (Part 2).
- 2026-12-11 — Milestone 3 done (ADR 0011): audio through LiveKit, the SFU permission is the lock. Verified in Chrome with a real livekit-server, plus mutation checks (grant, revoke). Known gaps listed in the ADR. Open: LiveKit Cloud vs self-hosted; phone access needs Cloud.
- 2026-12-12 — A second computer heard nothing: its browser could not reach LiveKit at ws://localhost:7880 (localhost is itself there). Not a lock bug. Made the failure visible and quiet; the real fix is a LiveKit address reachable from every computer (LiveKit Cloud, or the same network). Also found the ngrok token visible in `ps`; switched to a config file descriptor.
- 2026-12-12 — Audio verified through LiveKit Cloud (ADR 0012). Local livekit-server stopped. App on 7000 runs without --reload with the Cloud credentials from .env. Open: the other computer's real test; ngrok token rotation.
- 2026-12-12 — Meeting link in the address bar (`/m/<code>`, ADR 0013): copying the URL is enough to invite. The creator token stays out of the link.
- 2026-12-12 — Meetings now close (ADR 0014): idle monitor (PTT_EMPTY_LIMIT, 120 s) and a main-moderator End meeting button; both delete the LiveKit room and forget the meeting. Found while testing that the first E2E version passed vacuously (LiveKit drops emptied rooms by itself in ~20 s); tightened the waits and proved it with a mutation.
- 2026-12-12 — Audio bandwidth requirement (good audio, least bandwidth): measured 75 kbps with library defaults, tuned to ~18 kbps (24 kbps cap, no RED), ADR 0015. Honest gaps: fake-microphone beep instead of speech, DTX and quality not measured, wire overhead estimated. Next lever: longer packet time.
- 2026-12-12 — José listened to a real two-computer conversation at 24 kbps and judged 16 kbps would sound quite good: default lowered to 16 kbps (~12 kbps received). Quality is still only an informal judgment; 12 kbps is untested by ear.
- 2026-12-12 — Technology review (ADR 0016, proposed). Verified in the code: the ticker has no exception handling, LiveKit calls run inside the global tick (10 s SDK timeout), `Hub.create` ignores code collisions; hypothesis: slow clients block fan-out. Plan updated; P0 is small server-hardening work.
- 2026-12-12 — Reliability P0 done (ADR 0016): supervised ticker, concurrent per-room ticks with a budget, bounded LiveKit calls with a cooldown, slow-client isolation, unique meeting codes. 11 deliberate breakages are all caught. Found while testing: my first version lost track of a failed revoke; the test that expected the old behavior had to change. The slow-client risk was never reproduced; the fix is preventive.
- 2026-12-12 — Reconnection done (ADR 0017): resume tokens, grace period, auto-reconnect, rejoin on reload; 9 deliberate breakages caught, audio verified after a reconnect. Known gaps: a closed tab stays listed for the grace period, the token travels in the query string. Also made the E2E server wait up to 30 s to start (one run failed on a loaded machine).
- 2026-12-12 — Found through the tunnel's request log: a friend on another network got 403 on every WebSocket handshake because names with a space or accent were refused by the request validator; the page said only "disconnected". Fixed (ADR 0018). Lesson: all our tests used names like ana and bob, and a request-level validation failure is a silent 403; refusals need their own codes and reasons.
- 2026-12-12 — José: the first words are lost when pressing and the last are cut when letting go. Measured the real stages through LiveKit Cloud (mic live ~375 ms, listener hears ~580 ms, first turn ~920 ms) and built a cue (Wait... / Speak now, driven by readiness + 300 ms) and a 600 ms release tail (ADR 0019). Measuring also exposed that my 5 s cooldown after one failure silenced several turns, and that Cloud answers participant-not-found in ~1.1 s. Untested: a real microphone and phones.
- 2026-12-12 — José asked for the page to look like idea1.png. Mapped its video meeting to our audio floor (stage = who has the floor, tiles = participants, right panel = queue), vendored Poppins, kept every element id and list label so the 46 E2E flows still pass, and checked screenshots at desktop and phone width. Left out: a Leave button, chat, video, dark theme (ADR 0020).
- 2026-12-12 — "Create meeting doesn't work": it did work (POST 200) but gave no sign of a meeting; the log showed a visitor creating one and never entering it. My redesign made Create a quiet secondary button that only filled a field. Now name first, and Create starts and joins. Lesson: a button that technically succeeds can still read as broken; check what the person sees afterwards.
- 2026-12-12 — José: the moderator rules belong at the start, when the call is created, so they are clear. Moved the turn limit and the claim window to the lobby, validated them on the server, showed them to everyone as a Meeting rules card, and removed the in-meeting editor (ADR 0021). The `limits` command remains unused in the server.
- 2026-12-12 — José: the lobby should start with just two choices, Join the meeting (code field) and Create a meeting, and only Create reveals the rules form, always starting at 60 s and 7 s. Done; the `/meetings/defaults` endpoint was removed (the page's start values and bounds are fixed, a unit test keeps the bounds equal to the server's). The E2E helper sets a 2 s claim window in the form to keep tests fast.
- 2026-12-12 — José: a missing meeting should open a popup. Added a modal dialog for close code 4404 only (the status line stays, other refusals unchanged); a small UI detail, recorded in ADR 0020's revision notes.
- 2026-12-12 — José: optimize `sound/radio.mp3` (bandwidth, ideal format) for the join sound. Found that nothing played it and it was not even served, so I wired it up and re-encoded it as mono Opus (12 KB → 1.2 KB, MP3 fallback 1.6 KB), ADR 0022. Not heard on a real phone yet.
