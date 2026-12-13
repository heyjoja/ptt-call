# 0024 — Stuck talk button and silent connections on phones

- Status: accepted
- Date: 2026-12-12

## Context
Reported on phones: the talk button sometimes "hangs" (pressing does nothing), and it only comes back when someone
else speaks; from the other computers the phone never shows as able to talk. Two causes were found in the code:
1. **Lost touches.** `ptt.js` ended a press only on `pointerup`/`pointerleave`. A phone can cancel a touch
   (`pointercancel`: long press, system gesture) or hide the page, and then no `pointerup` ever comes, so the page
   believed the button was still held (heartbeats kept the floor) until another press.
2. **Silent sockets (hypothesis, not seen on a real phone).** A phone that sleeps or changes network (wifi to
   data) keeps a WebSocket that looks open but delivers nothing. `send()` only checks `readyState`, the server only
   sends on changes, and the page reconnects only when the browser reports a close, which on a dead link can take
   minutes. A message from the room (someone speaking) is what finally exposed the dead link.

## Decision
- Treat `pointercancel`, a long-press context menu and the page becoming hidden like letting go of the button
  (`ptt.js`), and switch off the iOS callout and tap highlight on the button.
- Add `ping` to the client messages; the server answers `pong` straight from the socket loop (no room logic).
- `liveness.js` pings every 5 s, and at once on `visibilitychange` (visible), `online` and `pageshow`. If nothing at
  all arrives within 3 s, `state.drop()` abandons that socket and goes through the normal reconnect with the resume
  token (ADR 0017), so the place, role and queue position are kept.

## Consequences
- A dead link is noticed in at most ~8 s (immediately probed on unlock), instead of whenever the browser decides.
- One tiny message per client every 5 s. A press made in the 8 s before detection is still lost; the label does not
  yet warn about it.
- Fixes 1 and the pong path are tested; whether 2 was the real cause on the reporter's phone is unconfirmed.

## Revision (ADR 0035 work)
The watchdog used to treat **any** message from the server as proof the link was alive. Since the signal icons
(ADR 0032) the server broadcasts to everybody on any level change, so a link that could receive but whose messages from
this person went nowhere (their heartbeats and presses lost) looked healthy, and the silent-connection test became
intermittent. Now only the pong carrying the id of that very ping counts: an unanswered ping drops the socket.
A test keeps the room busy while the person's own messages vanish and expects the reconnect.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Server-initiated ping only | The client would still not learn its own link is dead |
| Protocol-level WebSocket ping | Browsers do not expose it to page code |
| Reconnect on every unlock | Needless churn and a join sound for healthy links |

## Links
- Related: ADR 0008 (holder heartbeat), ADR 0017 (reconnection), ADR 0023 (phone layout)
