# 0037 — Who is talking: a pulsing avatar for everyone, measured on the device at no bandwidth cost

- Status: accepted
- Date: 2026-12-12

## Context
The owner asked that when somebody talks, their profile icon (the avatar with the first letter of the name) blinks in the
colour it was given, for everybody, as a sign that audio from that person is arriving. That is different from the
button hint, where the talk button's microphone blinks only for a person who talks with their own microphone off, and
not in red but in the button's own colour. The owner also asked to check that this does not raise the bandwidth, which
has to stay as low as possible. A last request: "taking the turn" on a tile is only a yellow hand, because the button
already says it.

## Decision
- **The pulse follows audio that is already here.** For each person whose audio the page receives (and for the person's
  own microphone while it is on) the page reads the sound level of that stream on the device (`speaking.js`, a Web Audio
  analyser that is not connected to any speaker): two loud moments within 1.2 s mean talking, none mean silence. No
  message is sent, no track is requested, nothing is asked of LiveKit: the only input is a stream that was going to be
  played anyway.
- **It shows everywhere that person's picture appears:** the stage avatar, their tile, the queue card and, for oneself,
  the avatar in the left bar. Every avatar carries `data-user`, so one signal finds all of them.
- **The pulse is the avatar's own colour:** a ring and a dip in opacity in `hsl(hue …)`, the hue it got from its name.
  Where animation is off (lite mode, reduced motion) a steady ring in the same colour stays, so it is never lost.
- **The old stage pulse (green, from the floor state) is gone:** it showed who *had the floor*, not who was heard.
- **The talk button's hint** (talking with the microphone off) blinks the microphone drawing and a soft halo in the
  button's own blue, never red. It is still only for the person who is muted, unlike the avatar pulse.
- **"Taking the turn" on a tile is only a yellow hand** (words stay for screen readers), like the raised hand.

## Bandwidth check (measured, listener, one person talking for 10 s, local LiveKit server)
| | Audio received in 8 s | App WebSocket | LiveKit WebSocket |
|---|---|---|---|
| Before the feature (2 runs) | 11,673 and 11,664 bytes | 230-266 B in 3-4 frames, 60 B out | 11,621 B in 15 frames |
| Indicator on (2 runs) | 11,681 and 11,570 bytes | 266 B in 4 frames, 60 B out | 11,621 B in 15 frames |
| Analysis switched off on purpose (2 runs) | 11,716 and 11,726 bytes | 266 B in 4 frames, 60 B out | 11,621-11,622 B in 15 frames |

All three are the same within run-to-run noise (about 1%): about 11.7 kbps of audio, which is the voice budget of
ADR 0015, and no new messages. A test (`test_showing_who_talks_adds_no_messages_to_the_call`) fails if a turn ever
carries a message type other than the usual ones, and the existing audio budget tests still pass.

## Consequences
- **Cost is CPU, not network:** one small analyser per person who talks, read ten times a second, and only while the
  page is visible. Not measured on a phone's battery.
- **iOS Safari** keeps its audio clock suspended until a tap, so the pulse starts after the first tap or key (the
  first press of the talk button counts). Where measuring is impossible the avatars simply do not pulse.
- Thresholds were tuned with Chrome's fake microphone (a beep twice a second), not real voices or noisy rooms.
- A listener with the sound muted on their device still sees the pulse, because it follows the stream, not the speaker.
- The tile ring that shows who *holds the floor* (green) stays; it is state, the avatar pulse is sound.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| The server announces who talks | A message per change to everyone: bandwidth for something each device can already see |
| LiveKit's active-speaker events | They need the server to judge speech; sparse sounds (and the test microphone) are not detected, and it ties the look to the SFU |
| Mark the floor holder as talking | The holder can hold the button and say nothing, and in open conversation several talk at once |

## Links
- Related: ADR 0015 (voice budget), 0028 (open microphones), 0034 (talk button, button hint), 0036 (hand icon)
