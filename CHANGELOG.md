# Changelog

## [Unreleased]
### Added

- Agent instructions (`AGENTS.md`, imported by `.claude/CLAUDE.md`), `consciousness.md`, ADR template and `.env.example`.
- `plan.md` and ADRs 0001-0009: floor control, WebRTC + LiveKit + Opus, Python, web-only, WebSocket signaling, queue priority with 7 s claim window, presence, holder heartbeat, E2E tests.
- Python project setup with uv: pytest (80% coverage gate), ruff, mypy strict; FastAPI, uvicorn and Playwright (dev).
- `Floor` state machine: first-press grant, FIFO queue with priority, 7 s claim window, 60 s turn limit, holder heartbeat; with tests.
- Demo page (`static/index.html`): hold-to-talk key/button, request-the-floor button, queue and connected lists, countdown, heartbeat and blur release; test guarding unique element ids.
- WebSocket signaling server (`room.py`, `hub.py`, `server.py`): rooms, presence, expiry ticker, heartbeat handling, shielded disconnect cleanup, demo page at `/`; limits via `PTT_TURN_LIMIT`, `PTT_CLAIM_LIMIT`, `PTT_BEAT_LIMIT`; unit, race and socket tests.
### Changed
### Fixed
