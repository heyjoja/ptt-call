# 0013 - The meeting code lives in the address bar (`/m/<code>`)

**Status:** accepted
**Date:** 2026-12-12
**Spec:** plan.md (Part 1)
**Deciders:** José Martínez

## Context
Sharing a meeting meant sending a code and asking people to paste it. The address bar never
changed, so copying the link opened the empty home page.

## Decision
- The shareable link is `/m/<code>`. The server serves the same page there (`GET /m/{code}`,
  code validated like every other name: letters, digits, `_` and `-`, up to 32).
- The page puts the code in the address with `history.replaceState` when a meeting is created
  and when a join succeeds, so copying the address bar is enough to invite someone.
- Opening a link prefills the meeting code and focuses the name field; the visitor types a name
  and joins. A link to a meeting that does not exist still loads the page, which then says
  "meeting not found" and leaves the address as it was.
- The creator token is **not** part of the link: it stays in `localStorage`, so a shared link
  never makes anyone a moderator.

## Consequences
- Inviting someone is copy-and-paste of the address bar; works from the ngrok URL and locally.
- There is no automatic join: a name is still required (and names are not identity, ADR 0005).
- Meetings live in memory, so a link stops working after a server restart, and when the meeting
  ends or stays empty too long (ADR 0014).
- `/m/` paths are served by the app, so static assets must be referenced with absolute paths
  (`/static/...`), as they already are.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| `/?m=<code>` query string | No new route | Uglier, the server cannot tell it from `/` | `/m/<code>` reads as a link to a place |
| `#<code>` fragment | No server change | Never reaches the server, easy to lose | Harder to evolve (e.g. checking existence) |
| Auto-join with a remembered name | One click less | Races a page refresh against its own old connection (name taken) | Not asked for; keep it explicit |

## Links
- Supersedes: N/A
- Related: 0005, 0010
