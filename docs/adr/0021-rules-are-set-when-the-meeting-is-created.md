# 0021 - The rules are set when the meeting is created

**Status:** accepted
**Date:** 2026-12-12
**Spec:** plan.md (Part 1), ADR 0010 (slice 4 page controls)
**Deciders:** José Martínez

## Context
The turn limit and the time someone has to start when called from the queue lived in a "Moderator tools" panel
inside the meeting. Only moderators saw them, they could change in the middle of a call, and the people
bound by the rules had no clear place to read them. The owner asked for the rules to be chosen when the call
is created, so they are clear from the start.

## Decision
- **At creation:** the lobby first offers two things: "Join the meeting" (with the code field) and a "Create a
  meeting" button. Only after pressing Create does the rules form appear, with the two values (each turn lasts up
  to N s; time to start when called, N s) **always starting at 60 s and 7 s**, which the person can change
  (Back returns to the first screen). `POST /meetings` accepts an optional JSON body
  `{turn_limit, claim_limit}`; what is left out uses the server's defaults. Values outside the allowed ranges
  (turn 5-3600 s, claim 1-120 s) are refused with 422 and nothing is created; the page flags the field first.
- **The form's start values and bounds are fixed in the page** (60/7, min/max in the HTML); a unit test checks the
  bounds against the server's ranges so they cannot drift. The first version read them from
  `GET /meetings/defaults`; that endpoint was removed because the owner wants "always 60 s and 7 s" whatever the
  server's env says. `PTT_TURN_LIMIT` / `PTT_CLAIM_LIMIT` now only apply to meetings created through the API
  without rules (and to the E2E suite, whose helper sets a 2 s claim window in the form).
- **Everyone sees the rules:** a "Meeting rules" card in plain language (one person speaks at a time; each turn
  lasts up to N s; N s to start when called; what moderators can do), plus the one-line summary.
- **No rule editor inside the meeting.** The "Moderator tools" panel keeps only the live action, taking the floor
  away, and says the rules were set at creation.
- **Kept underneath:** the `limits` WebSocket message and `ModeratedFloor.set_limits` (ADR 0010, slice 3) remain
  and are tested; the page just no longer offers them.

## Consequences
- Rules are fixed for the whole meeting, so what people read when they join is what applies.
- The unused `limits` command is dead weight until a "change the rules" flow exists (it would need to tell
  everyone); it can be deleted or brought back deliberately.
- A joiner sees the rules only once inside; a preview before joining would need an endpoint that confirms a
  meeting code exists, which was not added.
- Anyone can still create meetings with any rule in range; there is no rate limit yet (ADR 0016).
- The claim range starts at 1 s so tests can use short claim windows.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Keep the editor inside the meeting | Flexible | Rules can shift mid-call and few people see them | Against "clear from the start" |
| Both: creation and live editing | Most flexible | Two places, and a change affects people who agreed to the old rules | Simplicity and predictability |
| Fixed server defaults only | Nothing to choose | Every meeting has the same rules | The owner wants to choose them |

## Links
- Supersedes: the limits form of ADR 0010's slice 4 notes
- Related: 0006, 0010, 0020
