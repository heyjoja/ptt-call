# 0070 - Anyone may share their screen; a moderator can stop it

- Status: accepted
- Date: 2026-12-14

## Context
ADR 0069 left open that anyone can put their whole screen in front of everybody. José decided: anyone may share, and a moderator can stop the screen of whoever is in the spotlight.

## Decision
- Sharing stays open to everybody (no confirmation, no limit).
- A "Stop screen" button appears to moderators next to "Give floor" and "Make moderator" on the card of anybody whose screen is shared, in the spotlight (floating over the picture) and in the grid. It is never offered for your own screen: you have your own button.
- It sends `stop_screen` with the person's name. The server (`moderation.py`) checks that the sender is a moderator and the target is in the meeting, then `RoomAudio.stop_screen` asks the gate (`LiveKitGate.stop_screen`) to take the `screen_share` source away from that person for one second and give it back; LiveKit unpublishes a source that is no longer allowed. The microphone right is kept if they held the floor (or the microphones are open); the camera is never touched.
- The person is told in the status line ("A moderator stopped your shared screen"); their share button resets, and they may share again.

## Consequences
- A moderator can stop a screen, not prevent it: the sharer can start again straight away. Banning screens for one person would need a per-person permission the page does not have.
- The one-second pause is a measured shortcut (`screen_pause`): shorter pauses were not tried. If LiveKit is slow the screen may need a second click.
- Checked live in Chrome with two people and a fake screen: the moderator's button appears, the screen stops on both sides, the sharer sees the message and shares again. Not checked on a phone, or with a real screen.
