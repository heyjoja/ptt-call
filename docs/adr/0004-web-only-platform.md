# 0004 - Web-only platform

**Status:** accepted
**Date:** 2026-12-11
**Spec:** plan.md
**Deciders:** José Martínez

## Context
We need to pick the client platform(s) for v1 of ptt-call.

## Decision
Web only. The client is a browser app using WebRTC (via the LiveKit JS SDK). No desktop or
mobile native apps.

## Consequences
- Zero install; works wherever a modern browser does; WebRTC is native.
- PTT key events only fire while the tab is focused (no global hotkey); mitigated by an
  on-screen hold-to-talk button, which also covers touch devices.
- Mic access requires HTTPS and a user permission prompt.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Desktop app (Electron) | Global hotkey | Install friction, more work | Not needed for v1 |
| Native mobile | Best mobile UX | Two more codebases | Out of scope |

## Links
- Supersedes: N/A
- Related: 0001, 0002
