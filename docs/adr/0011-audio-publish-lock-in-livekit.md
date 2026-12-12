# 0011 - Audio: the publish permission in LiveKit is the lock

**Status:** accepted
**Date:** 2026-12-11
**Spec:** plan.md (milestone 3, Part 2)
**Deciders:** José Martínez

## Context
ADR 0001 says interruptions must be impossible by construction, and ADR 0002 picked WebRTC with
an existing SFU (LiveKit). We need audio where only the floor holder can be heard, even if a
client ignores the UI.

## Decision
- Every participant joins LiveKit with a **listen-only token** (`can_publish=false`, subscribe
  only, no data), minted by the server for the meeting code (room) and the user name (identity),
  valid 1 hour. It is sent over the signaling WebSocket right after joining
  (`{"type": "audio", "url", "token"}`), so only members of a meeting get one.
- The server grants **publish permission** (microphone only) to the floor holder with LiveKit's
  `UpdateParticipant`, and takes it away from the previous holder first. The call happens
  **before** the floor event is announced to the clients, so `granted` never beats the permission.
  Release, expiry, lost heartbeat, cut and leaving all pass through the same `Room.broadcast`.
- Failures talking to LiveKit are logged and swallowed: the floor keeps working without sound.
- Without `LIVEKIT_URL`, `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` audio is simply off
  (`NullAudio`); the page shows "Audio: not configured".
- Browser: the page publishes the microphone only while the server says it holds the floor,
  and mutes at once on key-up without waiting for the server. The `livekit-client` library is
  vendored (`static/vendor`, 2.25.0) so no third-party code loads at runtime.
- Self-hosted vs. LiveKit Cloud stays open: both work by changing the three variables.

## Consequences
- The SFU, not the page, enforces the lock: verified in real Chrome against a real LiveKit
  server (a listener forcing the publish, and a cut speaker forcing it again, are not heard;
  breaking the grant or the revoke makes those tests fail).
- Extra latency per floor change: one HTTP round trip to LiveKit before announcing.
- Known gaps (spike): (1) pressing PTT in the first moments after joining, before the browser has
  connected to LiveKit, makes the permission update fail ("participant not found"); it is retried
  on every room tick (0.5 s) while the holder keeps the floor, so it heals once the browser is
  connected, and a failing streak is logged once, not every retry; (2) a failed revoke is logged but not retried (`shortcut:`
  in `RoomAudio`), so a transient LiveKit error could leave a past speaker able to publish until
  their token expires; (3) tokens last 1 hour, longer meetings need a refresh; (4) the browser asks
  for microphone permission the first time someone holds the floor; (5) any computer other than
  the host (a phone, a colleague using the ngrok URL) cannot reach a LiveKit on the host's
  `localhost`: observed on 2026-12-12 (the second computer never joined LiveKit and the server
  logged 66 "participant does not exist" failures). The page now says which audio server it
  cannot reach. Use LiveKit Cloud, or the same network with a LAN address (then the page must be
  served over http from the LAN address, where the browser blocks the microphone); (6) latency and
  bad-network behavior are not measured; the E2E suite uses Chrome's fake microphone.
- `window.pttAudio` is a test seam (receiver stats, forced publish); it cannot bypass the lock.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Client-side mute only | No server call | Any client can ignore it | Defeats the purpose (ADR 0001) |
| Server mutes the published track | Keeps the permission | Speaker can unmute/republish | Revoking the permission prevents publishing at all |
| Own media server | Full control | Large effort | ADR 0002 |

## Links
- Supersedes: N/A
- Related: 0001, 0002, 0006, 0010
