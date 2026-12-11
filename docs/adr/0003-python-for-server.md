# 0003 - Python for the floor-control server

**Status:** accepted
**Date:** 2026-12-11
**Spec:** plan.md
**Deciders:** José Martínez

## Context
The floor-control service (ADR 0001) is a small, async, WebSocket-heavy service that talks to
an SFU (ADR 0002). Candidates were Ruby and Python.

## Decision
Python (asyncio + FastAPI/WebSockets, pytest for TDD). The SFU itself is not written in
either language, so the language only affects the control service.

## Consequences
- First-class async I/O and WebSocket support; official LiveKit server SDK.
- Strong ecosystem if we later add recording, transcription or audio analysis.
- Type checking via Pydantic at API boundaries (matches the security rules).

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Ruby (Rails/ActionCable) | Productive, good WebSockets | Smaller realtime/audio ecosystem, less mature SFU SDK | Weaker fit for realtime + future audio/AI features |

## Links
- Supersedes: N/A
- Related: 0001, 0002
