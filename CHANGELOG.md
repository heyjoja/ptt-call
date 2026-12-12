# Changelog

## [Unreleased]
### Added
- Closing meetings (ADR 0014): an idle monitor deletes the LiveKit room and forgets the meeting after `PTT_EMPTY_LIMIT` seconds (default 120) without people, and the main moderator gets an End meeting button (with confirmation) that announces `ended`, closes every connection and closes the room; new `audio_types.py`; 5 E2E flows and 12 unit tests.
- Shareable meeting link (ADR 0013): the page puts the code in the address bar (`/m/<code>`) when a meeting is created or joined, and opening that link prefills the code; `GET /m/{code}` serves the page (page routes live in `pages.py`); 4 E2E and 5 unit tests.

- Agent instructions (`AGENTS.md`, imported by `.claude/CLAUDE.md`), `consciousness.md`, ADR template and `.env.example`.
- `plan.md` and ADRs 0001-0009: floor control, WebRTC + LiveKit + Opus, Python, web-only, WebSocket signaling, queue priority with 7 s claim window, presence, holder heartbeat, E2E tests.
- Python project setup with uv: pytest (80% coverage gate), ruff, mypy strict; FastAPI, uvicorn and Playwright (dev).
- `Floor` state machine: first-press grant, FIFO queue with priority, 7 s claim window, 60 s turn limit, holder heartbeat; with tests.
- Demo page (`static/index.html`): hold-to-talk key/button, request-the-floor button, queue and connected lists, countdown, heartbeat and blur release; test guarding unique element ids.
- WebSocket signaling server (`room.py`, `hub.py`, `server.py`): rooms, presence, expiry ticker, heartbeat handling, shielded disconnect cleanup, demo page at `/`; limits via `PTT_TURN_LIMIT`, `PTT_CLAIM_LIMIT`, `PTT_BEAT_LIMIT`; unit, race and socket tests.
- Meetings and moderation, slice 1 (ADR 0010): `POST /meetings` returns a code and a secret creator token; joining an unknown code is refused; the creator joins with the token and is the main moderator, who can appoint and revoke moderators; roles are in every snapshot and shown on the demo page ("Create meeting" button). Server split into `session.py`, `roles.py`, `members.py`; 12 E2E flows.
- Moderator powers as pure logic (ADR 0010, slice 2): `ModeratedFloor` with `cut`, `give`, `move`, `remove` and `set_limits`; 16 tests.
- Moderator powers over the socket (ADR 0010, slice 3): `cut`, `give`, `move`, `remove` and `limits` messages, authorized for the main moderator and appointed moderators (others get `forbidden`); per-meeting limits in every snapshot; new `moderation.py`.
- Moderator controls on the demo page (ADR 0010, slice 4): panel with cut and per-meeting limits, queue reorder/remove, give floor, appoint/revoke moderators; limits shown to everyone; page JavaScript split into ES modules served from `/static`; 6 new E2E flows (18 in total).
- Audio gate (ADR 0011): listen-only LiveKit tokens sent on join, and the server grants publish permission to the floor holder only (revoking the previous one first, before announcing the floor event); optional, enabled by `LIVEKIT_URL`, `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET`.
- Audio in the demo page (ADR 0011): the page connects to LiveKit, publishes the microphone only while it holds the floor, plays the speaker and shows "Audio: ..." status; `livekit-client` 2.25.0 vendored in `static/vendor`; 5 audio E2E flows against a real `livekit-server` with Chrome's fake microphone (skipped if it is not installed), 23 E2E in total.
- ADR 0012: LiveKit Cloud for the shared demo (verified across two clients); the local livekit-server remains for development and E2E.
### Changed
- Voice audio default lowered from 24 to 16 kbps (`PTT_AUDIO_BITRATE`, ADR 0015 revised) after a listening check by the project owner; a listener now receives ~12 kbps of audio (11.5 measured through LiveKit Cloud, was ~75 originally). The E2E budget guard now fails above the cap itself, so going back to 24 kbps trips it.
- Voice audio budget (ADR 0015): the speaker publishes mono Opus capped at `PTT_AUDIO_BITRATE` (default 24 kbps, validated at startup, sent in the `audio` message) with RED off, DTX on and echo cancellation / noise suppression / gain control; a listener's received audio drops from ~75 to ~18 kbps (measured locally and through LiveKit Cloud); a new E2E flow fails if it goes over 1.3x the cap, and another checks that nothing is received when nobody speaks.
### Fixed
- Audio: a failing LiveKit permission update is logged once per streak instead of on every 0.5 s retry (66 identical tracebacks in half a minute), and the page says which audio server it cannot reach (`Audio: cannot reach the audio server (localhost:7880) from this computer`) instead of an unexplained failure. ngrok is now started through a file descriptor so the auth token no longer shows in `ps`.
