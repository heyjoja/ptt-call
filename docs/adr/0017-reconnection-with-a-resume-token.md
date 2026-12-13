# 0017 - Reconnection with a resume token

**Status:** accepted
**Date:** 2026-12-12
**Spec:** plan.md (Known gaps, milestone 5), ADR 0016 finding 5
**Deciders:** José Martínez

## Context
A refresh or a network blip removed the person at once: an appointed moderator lost the role, a
queued person lost their place, and a quick re-join could hit "name already taken" because the old
connection had not closed yet. The page did not reconnect either.

## Decision
- **Sessions are opt-in.** A client that connects with `session=1` gets a private message
  `{"type": "session", "resume": <token>, "grace": <seconds>}` right after joining (never broadcast).
  Clients without it behave as before: they leave the moment they disconnect.
- **A dropped session connection keeps its place** for `PTT_GRACE_LIMIT` seconds (default 15):
  it stays in the member list with its role and queue position, nobody is told, and its name stays
  reserved. When the time runs out the normal `left` happens.
- **Resuming:** connecting with `resume=<token>` takes the place over and broadcasts `resumed` (a
  normal snapshot). If the previous connection was still alive it is closed with code 4411, and a
  late close from it can no longer detach the new one. A token that is unknown, expired or
  belongs to someone else is refused with code 4412.
- **The page** keeps the session in `sessionStorage` (it survives a refresh, a new tab cannot take
  it over), reconnects by itself with growing waits (1, 2, 4, then 5 s) until the grace period plus
  5 s has passed, and on a reload of `/m/<code>` rejoins without any click. It does not retry on a
  refusal (not found, forbidden, name taken, ended, replaced by another tab); on 4412 it clears the
  session and asks the person to press Join.
- The floor rules do not change: a speaker whose connection drops still loses the turn through the
  3 s heartbeat (ADR 0008), and a person assigned the floor while away has the usual 7 s to claim it.
- LiveKit: every connection gets a fresh audio message, so a reconnected page rejoins LiveKit.

## Consequences
- A refresh or a short drop keeps role and queue place; verified in real Chrome (refresh as creator
  and as appointed moderator, a cut connection reconnecting by itself, audio working again after it).
- **Closing a tab leaves the person listed for up to the grace period**: a refresh and a close look the
  same to the server, and `pagehide` cannot tell them apart.
- During the grace period others see the person as present; there is no "reconnecting" indicator yet.
- The resume token is a bearer secret. It travels in the WebSocket query string, like the creator token,
  so it can appear in server or tunnel access logs; moving both into the first message or a header is a
  later hardening step. Tokens are not rotated on each resume.
- An empty meeting is closed `grace + PTT_EMPTY_LIMIT` seconds after the last person leaves.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Keep the name only (re-join by name) | No tokens | Anyone could take a dropped person's place and role | Names are not identity |
| Always on for every client | Simpler protocol | Breaks clients and tests that expect an immediate `left` | Opt-in costs one parameter |
| Resume token in `localStorage` | Survives closing the tab | A second tab could take the place over | `sessionStorage` is per tab |
| No grace period, only auto-reconnect | Simple | Everyone sees the person leave and the role is lost | The point is to keep the place |

## Revision (ADR 0030)
With a data folder (the default) the session token is kept, as a hash, after the grace period, so a person who was
removed can still resume until they join again or the meeting ends; a server restart no longer loses the place.

## Links
- Supersedes: the "roles die with the connection" limit of ADR 0010
- Related: 0005, 0008, 0010, 0014, 0016
