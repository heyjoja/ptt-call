# 0012 - LiveKit Cloud for the shared demo

**Status:** accepted
**Date:** 2026-12-12
**Spec:** plan.md (Part 2, self-hosted vs. Cloud open question)
**Deciders:** José Martínez

## Context
ADR 0011 left open whether LiveKit runs on our machine or on LiveKit Cloud. A local
`livekit-server` only works for clients on the host itself: a second computer on another network
reached `ws://localhost:7880`, which is its own machine, so it never joined the audio room.

## Decision
- The shared demo (ngrok URL, phones, colleagues on other networks) uses **LiveKit Cloud**.
  Its three values (`LIVEKIT_URL` as `wss://…livekit.cloud`, key, secret) live in the git-ignored
  `.env`; the app reads them unchanged.
- The local `livekit-server` stays available for development and for the E2E audio suite, which
  starts its own throwaway server.

## Consequences
- Audio works across networks without the host's address being reachable. Verified 2026-12-12:
  two Chrome clients on the Cloud project, speaker heard by the listener, audio stopped on release.
- Cloud is a third-party dependency with its own limits, quotas and cost tier; check them before
  any load test (milestone 5).
- The `livekit-api` Python SDK accepts `wss://` and converts it to HTTPS for its server calls, so
  no code change was needed.
- The secret is only in `.env`; it must be rotated if it is ever pasted into a chat or a file.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Self-hosted on the laptop | Free, private, no account | Only reachable from the host's `localhost` | Breaks for any second computer |
| Self-hosted on a server we rent | Full control | Ops work: TLS, UDP ports, updates | Premature before the product is validated |
| Public LAN address | No account | Browsers block the microphone without https; only one network | Not usable beyond the office |

## Links
- Supersedes: the open question in 0011 about self-hosted vs. Cloud
- Related: 0002, 0011
