# 0002 - WebRTC + SFU + Opus for audio

**Status:** accepted
**Date:** 2026-12-11
**Spec:** plan.md
**Deciders:** José Martínez

## Context
Floor control (ADR 0001) needs a media path where the server can drop audio from anyone who
does not hold the floor, with low latency and good voice quality.

## Decision
Use WebRTC with Opus (mono voice, ~24-32 kbps) through an existing SFU; we do not build our own.
Chosen SFU: LiveKit (open source, self-hostable or hosted, official Python server SDK). We build
only the floor-control service on top. Self-hosted vs. LiveKit Cloud is still open.

## Consequences
- Low latency, NAT traversal, echo cancellation and noise suppression come built in.
- The SFU is the enforcement point for the floor.
- Adds an infrastructure dependency (self-hosted or hosted).

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| P2P mesh | No server media cost | Cannot enforce the lock, poor scaling | Breaks ADR 0001 |
| Custom media server over WebSocket | Full control | Large effort, worse quality/latency | Reinventing WebRTC |
| Hosted SFU service | Fastest to ship | Vendor cost/lock-in | Open: decide with stack |

## Links
- Supersedes: N/A
- Refined by: 0011 (publish permission as the lock)
- Related: 0001
