# 0032 — Signal quality as one bit, shared with the room

- Status: accepted
- Date: 2026-12-12

## Context
The owner asked that every device judge its own signal locally and tell the server only one logical bit (1 good, 0 bad),
so that everyone in the room sees who has a weak link: a red icon when it is bad, green when it is very good, and a
medium state when the bit stops arriving (silence between 5 and 10 s is medium, over 10 s is bad). The goal is to spend
as little network as possible, and to check whether those times are right.

## Measured first
- One heartbeat exchange (the 5 s ping and its pong) is about **26 bytes of WebSocket payload** (measured at a proxy:
  about 5 bytes per second over 60 idle seconds, because the connection compresses repeated small messages). The cost
  that remains is the per-message TCP and TLS headers, about 150 to 230 bytes per exchange (estimated), so the number of
  **messages** matters and the size of the bit does not.
- Forwarding every heartbeat to the room would cost each person 0.6-0.9 MB/h at 10 people and 3.5-4.9 MB/h at 50 (29 MB/h
  if each forward carried a snapshot), and the server would send 490 messages per second at 50 people.

## Decision
- **The device computes its own bit** from its smoothed round trip, with two thresholds so it does not flap: it becomes
  0 above 1200 ms and returns to 1 below 800 ms. A worse reading counts at once; a better one only gradually.
- **It sends the bit only once per connection and when it changes** (`{"type":"sig","q":1}`, no reply). The ping it
  already sends every 5 s is the heartbeat that proves it is alive, so the bit adds no periodic traffic.
- **The server judges silence**, in heartbeats of `PTT_SIGNAL_EVERY` (default 5 s): medium after 1.5 heartbeats without
  hearing from the person (7.5 s), bad after 2.5 (12.5 s), each stretched by that person's reported slow-link patience
  (ADR 0031). A heard heartbeat or a bit brings the level back to what the last bit said.
- **The room is told only when a level changes**, in one small message per tick for all changes
  (`{"type":"signal","levels":{"bob":0}}`, about 40 bytes), never per heartbeat. A newcomer gets the whole map once.
  A steady link costs the room nothing, and going quiet costs two messages (medium, bad) and coming back one.
- **Icon:** three bars on each participant tile, green (good), amber (medium), red (bad), grey (not known yet), with an
  accessible label ("Signal: good"). The period is sent to the client in the session message and remembered across
  refreshes, so one setting changes both ends.

## Are the times right? (the analysis asked for)
The 5 s and 10 s are the right order of magnitude but too tight for a 5 s heartbeat: the silence seen by the server just
before the next heartbeat is already 5 s plus jitter, so "medium after 5 s" would flicker on a perfectly healthy link, and
each flicker would be announced to everybody. Thresholds should be multiples of the heartbeat, not fixed seconds.

| Heartbeat | Cost per person (idle) | Medium after | Bad after | Verdict |
|-----------|------------------------|--------------|-----------|---------|
| 2.5 s | 208-321 KB/h | 3.8 s | 6.2 s | Fast, but doubles the idle traffic for little |
| 3.3 s | 156-241 KB/h | 5 s | 8.3 s | Gives the owner's 5 s and about 8 s |
| 4 s | 130-200 KB/h | 6 s | 10 s | Gives the owner's "bad after 10 s" exactly |
| **5 s (chosen)** | **104-160 KB/h** | **7.5 s** | **12.5 s** | The ping already exists: the bit is free |
| 10 s | 52-80 KB/h | 15 s | 25 s | For metered or satellite links (`PTT_SIGNAL_EVERY=10`) |
| 15 s | 35-53 KB/h | 22.5 s | 37.5 s | Too slow: a dead person stays green for 22 s |
| 30 s | 17-27 KB/h | 45 s | 75 s | Too slow for turns of 7 to 60 s |

Chosen: keep the heartbeat at 5 s (it is needed anyway by the liveness check, so the signal costs nothing extra),
medium after 7.5 s and bad after 12.5 s. Going to the owner's exact 5 s / 10 s would need a 3.3 to 4 s heartbeat, 30 to
50% more idle traffic. The idle cost is small next to a page load (53 KB) but is the only traffic when nobody speaks, so
`PTT_SIGNAL_EVERY=10` is the lever for expensive links. Not worth going below 3 s or above 15 s.

## Consequences
- Verified: a steady link produced no signal messages in 21 s while two people were connected (test), idle bytes did
  not change (197 B sent and 115 B received in 60 s, as before), a link made bad turned red for everyone and then green again
  (the test allows 30 s and 40 s; the real times were not recorded), and a silent person turns amber then red.
- The 800 and 1200 ms thresholds are a judgement from the measurements in ADR 0031 (a 2 s round trip still works), not
  from listening tests: tune them with real users. A tab in the background throttles its timers and will look amber or
  red, which is the honest answer (it cannot respond).
- The client reports its own verdict, so a lying client can show itself green; silence is judged by the server and
  cannot be faked. The icon is informative: it changes no turn, claim or permission.
- Not done: an icon in the header for one's own link beyond the existing label, history, or telling moderators who is
  weak in a single place.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Send the bit with every heartbeat | Same value, more bytes, and it hides the point that only changes matter |
| Forward every heartbeat to the room | 3.5-29 MB/h per person at 50 people, 490 messages per second in the server |
| The receiving client judges silence | It never sees the heartbeats (we do not forward them), only the server can |
| Fixed 5 s and 10 s thresholds | Flicker on healthy links; thresholds must scale with the heartbeat |

## Links
- Related: ADR 0024 (liveness), 0031 (slow links, slack), 0017 (sessions)
