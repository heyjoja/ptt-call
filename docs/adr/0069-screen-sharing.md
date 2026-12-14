# 0069 - Screen sharing with a button of its own

- Status: accepted
- Date: 2026-12-14

## Context
José asked for screen sharing with an icon that refers to it. The LiveKit client already in the page publishes screens, but the server only allowed the camera (ADR 0061), so the browser refused with `insufficient permissions`.

## Decision
- **Permission.** Every token and the gate's permission now include the `screen_share` source next to `camera`, for everybody; the microphone still comes with the floor (ADR 0011, 0061). Tests (`test_livekit_gate.py`, `test_audio_config.py`, `test_server_audio.py`) assert it.
- **Button.** A monitor with an up arrow (`#share-screen`), beside the camera button; highlighted in blue while sharing. Its tooltip says "Share your screen" / "Stop sharing your screen". A refusal or a cancelled browser picker says so in the status line.
- **Showing it.** The shared screen replaces the person's picture in their tile, as the camera does (`share.js`, `roster.js`). It is letterboxed on dark (`object-fit: contain`) so text stays readable, and it is never mirrored. Its sound is not played (the screen is muted here; the call's audio is separate).
- The browser's own "Stop sharing" button ends it on our side too.

## Consequences
- Anyone who can join the meeting can put their whole screen in front of everybody, and a moderator cannot turn it off yet. This is the same openness as the camera, but a screen shows more (open mail, passwords on screen). Worth deciding: moderators able to stop a screen, or a confirmation before the first share.
- Screens use more bandwidth than a 640x480 camera; nothing limits how many share at once.
- Checked in headless Chrome with a fake screen source: the publish succeeds, and a second person's page receives the screen video. Not checked: a real screen, a phone, or how it reads at full size.
