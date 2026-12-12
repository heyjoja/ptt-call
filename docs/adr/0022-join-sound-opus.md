# 0022 — The join sound: tiny Opus file, played when anyone enters

- Status: accepted
- Date: 2026-12-12

## Context
`sound/radio.mp3` (stereo, 44.1 kHz, 128 kbps, 12 KB, 0.68 s) was in the repo but nothing played it and it was
outside the static folder, so it was never served. The owner wants it to play when someone enters a meeting (or
when they enter), delivered with the least bandwidth and in the ideal format.

## Decision
- **Format:** Ogg Opus, mono, 24 kHz, 16 kbps (`static/sound/radio.ogg`, ~1.2 KB, about 10x smaller). Opus is the
  best codec for short sounds at tiny sizes and is the codec the app already uses for voice. The leading silence
  is trimmed and the last 15 ms fade out so it does not click. The peak level stays equal to the original's.
- **Fallback:** `radio.mp3` (mono, 22 kHz, 24 kbps, ~1.6 KB) for browsers that cannot play Ogg Opus (older
  Safari); the page picks one with `canPlayType`, so only one file is ever downloaded.
- **When:** on every `joined` message, which carries both my own entry and a newcomer's. A reconnection sends
  `resumed`, so it does not ring again.
- **Master:** the original stays in `sound/radio.mp3`; the ffmpeg commands to rebuild the two files are in
  `static/sound/README.md`.
- Playback errors (a browser refusing autoplay before the first tap) are ignored: the sound is a nicety.

## Consequences
- The page downloads ~1.2 KB once (cacheable) instead of 12 KB.
- The sound is audible only if the device volume allows it; there is no mute switch yet.
- A real ear check on phones is still pending; the levels were checked with ffmpeg, not by listening.

## Alternatives Considered
| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Keep the 12 KB MP3 | No work | 10x more bytes, stereo and 44.1 kHz for a click | The owner asked for the least bandwidth |
| MP3 only, mono 24 kbps | Plays everywhere | Roughly 30 % bigger than Opus | Kept only as a fallback |
| AAC/M4A | Plays everywhere | ~3 KB because of container overhead | Bigger than both |
| Synthesize it with Web Audio | 0 bytes | Would not be the owner's sound | They want that sound |

## Links
- Related: 0015, 0020
