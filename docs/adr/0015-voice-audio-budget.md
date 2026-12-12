# 0015 - Voice audio budget: mono Opus capped at 16 kbps, no RED

**Status:** accepted
**Date:** 2026-12-12
**Spec:** plan.md (Part 2)
**Deciders:** José Martínez
**Revised:** 2026-12-12 (same day) - default cap lowered from 24 to 16 kbps after a listening check, see "Why these values".

## Context
Good audio at the lowest possible bandwidth is a core requirement of a call. ADR 0011 left the
page on `livekit-client`'s defaults, which are tuned for music (48 kbps) and add RED
(redundant audio, roughly doubling the data).

## Measurements
RTP payload received by a listener from one speaker (2026-12-12, Chrome with its fake
microphone, local LiveKit, 6 s windows; the same ~18 kbps was measured through LiveKit Cloud):

| Publish settings | Payload |
|------------------|---------|
| Library defaults (what ADR 0011 shipped: 48 kbps music preset + RED) | ~75 kbps |
| 24 kbps speech preset, RED on | ~39 kbps |
| 24 kbps speech preset, RED off (first choice) | ~18 kbps |
| **16 kbps, RED off (adopted)** | **~12 kbps** (11.5 through LiveKit Cloud) |
| 12 kbps ("telephone"), RED off | ~8 kbps |
| 24 kbps, RED off, DTX off | ~18 kbps (no change with this source) |

## Decision
- The speaker publishes **mono Opus capped at `PTT_AUDIO_BITRATE`** (default 16 000 bits/s,
  accepted range 6 000-128 000; anything else stops the server at startup with a clear error).
  The server sends it in the `audio` message, so it can be tuned without touching the page.
- The page asks LiveKit for `audioPreset: {maxBitrate}`, `red: false`, `dtx: true`,
  `forceStereo: false`, and captures mono with echo cancellation, noise suppression and automatic
  gain control.
- A listener already receives exactly one stream (the speaker's), and nothing at all while the
  floor is free; both are guarded by tests.
- **Budget guard:** an E2E flow measures the listener's received payload and fails above the cap
  (16 kbps at the default; ~12 is measured). Going back to the library defaults (74 kbps),
  switching RED on (38 kbps, measured at the 24 kbps setting) or ignoring the setting and using 24 kbps
  (18 kbps) each make it fail, verified by reintroducing them.

## Why these values
24 kbps is LiveKit's own speech preset and was the first choice. On 2026-12-12 the project owner
held a real conversation between two computers through LiveKit Cloud and judged that **16 kbps
"sounds quite good"**, so the default dropped to 16: roughly another third saved. 12 kbps
("telephone") is the next step down but nobody has listened to it. RED trades bandwidth for
resilience to packet loss; with one speaker at a time we choose the bandwidth, and Opus in-band FEC
remains available.

## Consequences
- A listener pays about 12-16 kbps of audio payload instead of 75.
- **On the wire it is more.** At the usual 50 packets per second each packet carries roughly 50
  bytes of headers (RTP 12, SRTP 10, UDP 8, IPv4 20), about +20 kbps: now the headers weigh more
  than the audio itself (~32 kbps on the wire at the 12 kbps average). This is an estimate from standard values, not a measurement.
- Caveats: the fake microphone plays a beep, not speech, so real voice (variable rate, with
  pauses that DTX removes) will differ; DTX savings were **not measured**; **subjective quality was
  judged only informally**: one listener, one conversation; no formal listening test,
  no test under packet loss or on mobile networks; lossy networks may sound choppier without RED, the first
  thing to check if users complain (one flag to switch back).
- Next levers, **not done and unverified**: a longer packet time (40-60 ms) would cut header
  overhead by half or more at the price of 20-40 ms latency, fine for push-to-talk, but needs
  SDP-level control that `livekit-client` does not expose; a 12 kbps cap if a listening check allows it;
  measuring on real phones and mobile networks.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Keep the library defaults | No work | 4x the bandwidth | Against the requirement |
| 12 kbps "telephone" | Lowest | Audibly worse voice, no listening test | Quality is also a requirement |
| Keep RED on | Robust to loss | 2x data | One speaker at a time; FEC remains |
| Fixed constants in the page | Simpler | Retuning needs a page change | A server setting is one line |

## Links
- Supersedes: the default publish settings assumed in ADR 0011
- Related: 0002, 0011
