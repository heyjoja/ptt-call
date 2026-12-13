# 0031 — Slow and high-latency networks

- Status: accepted for items 1-4 and the preload gate (implemented 2026-12-12); items 5-7 still proposed
- Date: 2026-12-12

## Context
The owner asked what it would take to run the app where internet is very slow. Measured today (details in `doctor.md`):
the first page load is 689 KB in 27 requests with no compression or caching (16 s on slow 3G, 116 s on 2G); the audio is
about 12 kbps received but its packet headers are not measured; and the 3 s pong deadline of ADR 0024 makes a healthy
link flap at a 3.4 s round trip (3 forced reconnects in 30 s, a press never delivered), while 2.0 s still works.
Signalling is negligible.

## Decision (proposed order)
1. Compress text (gzip, brotli later) and cache headers: app files revalidated, libraries for a day (hashed names later).
2. Load `livekit-client` lazily, preload the modules in parallel, add a lite mode (system fonts) and a service worker for
   the app shell; budget under 60 KB gzipped before the audio library.
3. Make the liveness deadline, the speaker's heartbeat limit, the claim window and the reconnect window follow the
   measured round trip (deadline at least 4x the smoothed round trip, up to about 20 s).
4. Show link quality instead of a false "reconnecting".
5. Measure, then lengthen the audio packet time (40-60 ms); a "low data" profile; in-band FEC when loss is seen; TURN
   over TCP 443; regional hosting and a CDN.
6. Later and separately: phone dial-in (SIP) with keypad floor control, and an asynchronous voice-message mode (its own
   ADR: it stores speech and gives up the live floor).
7. Keep the experiments as tests (page-weight budget, a delay-proxy flapping test at a 3.4 s round trip).

## Implemented (2026-12-12)
- **1.** `GZipMiddleware` for text; app files `Cache-Control: no-cache` (always revalidated), libraries, fonts and sounds
  one day. No brotli and no hashed file names yet.
- **2.** `livekit-client` is loaded by `livekit_loader.js` when a meeting has audio; every app module is preloaded with
  `<link rel="modulepreload">` (injected by the server, so it cannot drift) instead of a bundler, which flattens the
  waterfall without a build step; lite mode (`?lite=1`, data saver, 2g/3g, remembered) uses system fonts and no
  animation; a service worker (`/sw.js`, versioned by a hash of the files) keeps the app shell and opens the page offline.
- **3.** The client times each ping with an id, keeps a smoothed round trip, and waits 4x of it (3 s to 20 s; the first
  ping 10 s; a ping that timed out doubles the next wait, so a link that suddenly got slower is dropped at most once).
  The client reports its round trip with its pings; the server gives that person extra patience, twice the round trip
  up to 20 s, on the speaker heartbeat limit and on the claim window, never on the turn limit. The reconnect window was
  already configurable (`PTT_GRACE_LIMIT`).
- **4.** A "Good / Slow / Weak link" label next to Live (under 350 ms, under 1.2 s, slower; the weak one says others may
  hear you late), and the talk button says "Waiting for the server…" when a press has had no answer for 0.7 s.
- **Preload gate (asked by the owner).** When the connection looks slow (data saver, 2g/3g by the browser, `?slow=1`, or
  the page itself took over 2.5 s to arrive) the lobby first shows a progress bar and downloads the audio library and
  the join sound one after another from a manifest (`/preload.json`, with the real and the compressed sizes), keeps the
  join and create controls inert, delays the automatic rejoin of a saved session and the service worker registration
  until it ends, and only then lets the call start; the library is then read from the cache. If a download fails the
  person is told, nothing stays locked, and a button tries again.

## Consequences
Items 1 to 4 and the gate are built and measured (see `doctor.md`). Not built: items 5 to 7. Packet loss, jitter, UDP blocking and
real carriers are still unmeasured, so the order after item 4 may change once they are.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Leave it and say "needs 3G or better" | Excludes the regions the question is about, and the flapping is a bug even at 3.4 s |
| A separate lite app | Two codebases for one layout; a lite mode of the same page is cheaper |
| Video-style adaptive bitrate only | Audio is already low; the page weight and the timeouts are what fail |

## Links
- Related: ADR 0015 (audio budget), 0017, 0024 (liveness), 0027 (`doctor.md`)
