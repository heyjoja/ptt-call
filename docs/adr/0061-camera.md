# 0061 - Anyone may turn their camera on

- Status: accepted
- Date: 2026-12-13

## Context
José asked to add the library to turn the camera on. The LiveKit client already vendored for audio (`static/vendor/livekit-client.umd.js`, ADR 0031) also does video, so no new dependency is needed. The server only granted the microphone (ADR 0011): every token was `can_publish=False` and the floor holder got `MICROPHONE`.

## Decision
- No new library: the same lazy-loaded LiveKit client publishes and plays video (`static/camera.js`, 640x480 at 24 fps, small on purpose).
- Permission: every token carries `can_publish=True` with `can_publish_sources=["camera"]`; the gate grants `[MICROPHONE, CAMERA]` to the floor holder and `[CAMERA]` to everybody else. The microphone lock of ADR 0011 stays exactly as it was; the camera is not tied to the floor.
- A camera button next to the call buttons (shown once audio is connected) turns it on and off. A person's video replaces the initials in their tile (yours is mirrored); the name and badges stay on top.

## Consequences
- Video costs far more bandwidth and LiveKit Cloud minutes than the 16 kbps voice budget of ADR 0015; nothing limits how many cameras are on at once yet.
- The camera is a new thing a stranger on the public link can show; there is no moderator control to turn someone's camera off yet.
- A browser that denies the camera shows a message in the status line.
