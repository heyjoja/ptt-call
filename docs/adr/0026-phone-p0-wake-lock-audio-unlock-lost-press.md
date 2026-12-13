# 0026 — Phone P0: screen kept on, sound unlock, lost presses

- Status: accepted
- Date: 2026-12-12

## Context
ADR 0025 listed three risks of using a phone as a walkie-talkie: a locked screen stops listening, iOS Safari can keep
remote audio silent until a tap, and a press that cannot be sent vanished without a cue.

## Decision
- **Screen on** (`wakelock.js`): request a Screen Wake Lock when the meeting view opens, release it on leaving, and ask
  again whenever the page becomes visible (the system drops it when hidden). Unsupported or refused is silent.
- **Sound unlock** (`unlock.js`): after the audio room connects, call `startAudio()`; if the browser reports playback
  blocked (`AudioPlaybackStatusChanged`), show a "Tap to enable sound" button in the stage that calls `startAudio()`.
- **Lost press** (`ptt.js`, `state.js`): `send()` now says whether it sent. A press that cannot be sent writes "Not
  connected" in the status line, vibrates and does not start a turn. A press that is sent also pings (ADR 0024), so a
  dead link is found at the moment someone needs it.

## Consequences
- Costs battery while a meeting is open on a phone (the price of a radio that listens).
- Verified with stubs and a real LiveKit server in Chrome; **not on an iPhone or a locked Android**: the real effect of
  the wake lock and of the blocked-playback event is unconfirmed until the phone checklist (ADR 0025) is run.
- A press on a zombie socket (looks open) is still sent into the void; the ping on press makes the page reconnect
  within ~3 s but that press is lost.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Play a silent looping sound to keep the page alive | Hack, drains battery, unreliable on iOS |
| Auto-unlock only, no button | Cannot be proven to work on iOS without a device |

## Links
- Related: ADR 0024, ADR 0025
