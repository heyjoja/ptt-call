# 0128 — Weigh less on slow links, without losing any design or function

- Status: accepted
- Date: 2026-12-15

## Context
The owner asked to make everything weigh as little as possible on a very slow connection (3G), keeping every design and every feature; the whiteboard and screen sharing are not expected to work well there, but video should be as good as the link allows. Measured before changing anything (sizes as sent, gzip):

| What | Before | Note |
|---|---|---|
| `logo.png` | 551 KB | 1408 px picture, shown at 52 px at most; ADR 0041 had asked for a small copy |
| App JS (76 modules) | 86 KB | all needed at start, so preloading them is not waste |
| CSS (16 files) | 32 KB | |
| Fonts (5 Poppins weights) | 39 KB | already woff2, latin subset |
| `livekit-client` | 160 KB | needed to join a call; loaded on entering, with a progress bar on slow links (ADR 0031) |
| MediaPipe (blur) | 2.8 MB (wasm) | only when somebody turns blur on |

The first page used to cost about 720 KB, 77% of it the logo.

## Decision
- **Logo:** `static/logo.webp`, 256 px with transparency, 6 KB (the 1408 px original stays in `design/`). 256 px still covers the 52 px mark on a 2x or 3x screen. `logo.png` is deleted. The first page now costs about 170 KB.
- **Video, only as much saving as the link needs (owner's rule: a good link keeps good quality):**
  - `adaptiveStream` is on **only when the link is slow** (`slowLink()` in `link.js`: `?slow`, data saver, 2g/3g, or a page that took over 2.5 s to arrive, the same test as the slow-link preload of ADR 0031). Then each viewer receives the simulcast layer its tile needs. On a good link it is off, so everybody receives the best layer, as before.
  - `dynacast: true` always: the sender stops encoding a layer only when nobody is subscribed to it, so no viewer loses quality; it just saves the sender's CPU and upload.
  - Simulcast was already on by default in the library; the capture stays 640x480 at 24 fps.
  - The test for a slow link now lives in one place (`link.js`), used by `preload.js` and `audio.js`.
- Not changed: audio (16 kbps mono Opus with DTX, ADR 0015), the slow-link preload (ADR 0031), the service worker, the join sound (3 KB, ADR 0127), and everything the owner designed.

## Consequences
- A guard test (`tests/test_weight.py`) fails if the logo grows past 20 KB, if a picture over 100 KB is added to the page, or if the video options change (adaptive only on a slow link).
- The link is judged once when the call starts: if it gets worse in the middle of a call, adaptive video does not switch on by itself (LiveKit still lowers a sender's bitrate when the network drops). Not measured in a real call or on a throttled link.
- Rejected first version: `adaptiveStream: true` for everybody. It picks a layer by tile size, not by bandwidth, so a good link could have received less than the best layer.

## Not done (and why)
- **Brotli:** would save roughly 15-20% of the text files (about 25 KB), but needs a new dependency; the server gzips today. Worth doing only if the page itself is still too heavy.
- **Fewer font weights:** each is 8 KB and all five are used in the design.
- **Smaller `livekit-client`:** it is the vendor's build; slimming it is risky and the gain is unproven.
- **Lower screen-share quality by default:** it would hurt people on good links; it is already not expected to work on 3G.

## Links
- Related: ADR 0031 (slow links), ADR 0041 (isologo; its note about a small logo was no longer true), ADR 0015 (audio bitrate), ADR 0127 (join sound)
