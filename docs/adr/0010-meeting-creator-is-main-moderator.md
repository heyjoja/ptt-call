# 0010 - The meeting creator is the main moderator

**Status:** accepted; implemented in 4 slices (meetings and roles, floor powers, server messages, page controls)
**Date:** 2026-12-11
**Spec:** plan.md (Part 1)
**Deciders:** José Martínez

## Context
ADR 0001 left moderators open: "only if defined when the call is created". We now know who they
are and where they come from.

## Decision
- **The person who creates the meeting is always its main moderator.** Every meeting therefore
  has at least one moderator.
- **The main moderator can select other moderators.** Other moderators are appointed by the main
  moderator; participants cannot make themselves moderators.
- Roles: `main moderator` (the creator, exactly one), `moderator` (appointed), `participant`.
- Supersedes the earlier idea that a meeting may have no moderators.
- **Creation:** an explicit "Create meeting" button generates a meeting code and a secret creator
  token. Whoever holds the token is the main moderator; the code is shared with participants.
- **Moderator powers** (main moderator and appointed ones): take the floor away from the speaker
  (it passes to the next in the queue), give the floor to a specific person (skipping the queue
  order), manage the queue (remove or reorder people), and adjust that meeting's turn limit and
  claim window. Only the main moderator appoints or removes moderators.

## Revision (ADR 0030)
Roles are now also written to the meeting's `chat.sqlite`, and given back only to the person who proves who they are
(the creator token for the main moderator, the person's own session token for an appointed moderator). A plain
join under the same name never inherits a role.

## Consequences
- Rooms stop being created by the first join: a meeting must exist before people can join it.
  Identity is self-declared with no auth, so the creator is proven with the secret token, not by name.
- Moderator actions are authorized on the server, never trusted from the client.
- Per-meeting turn and claim limits (instead of the global env values) come with this change;
  the env values become the defaults.
- Open details: can moderators be appointed at any time or only at creation; can the main
  moderator hand over the role; what happens if the main moderator disconnects; what happens to
  the token if the creator loses it.

## Implementation notes (slice 1, 2026-12-11)
- `POST /meetings` -> `{code, token}` (code = 8 url-safe chars, token = 22). Joining requires an
  existing meeting: `/ws/{code}?user=..&token=..`; unknown code closes with 4404, an invalid token
  with 4403, a duplicate name with 4409.
- Presenting the valid token on join makes that connection `main`. The token *is* the authority:
  whoever holds it is a main moderator, so keep it secret (the page stores it in `localStorage`
  per code so a refresh keeps the role). Normally exactly one connection uses it.
- Client messages `appoint {target}` and `revoke {target}` (main only; target must be connected and
  not already a moderator). Server events `role` (broadcast) and `forbidden` (only to the actor).
  Every snapshot carries `roles` (`{name: "main" | "moderator"}`, participants omitted).
- **Roles belong to the live connection**: when someone leaves they lose it, so a later namesake
  is a plain participant (names are not identity). Appointments therefore did not survive a refresh; they now do within the grace period (ADR 0017).
- Meetings live in memory; closing them is covered by ADR 0014 (idle monitor and End meeting).
- UI controls: see the slice 4 notes below.

## Implementation notes (slice 2, 2026-12-11): powers in `ModeratedFloor`
`ModeratedFloor(Floor)` in `moderated_floor.py`; pure logic, no authorization (slice 3 checks
the caller's role). Semantics chosen:
- `cut(now)`: takes the floor from the speaker, or from the pending user if nobody speaks
  (event `cut`); the next in the queue is assigned. The cut user is not re-queued.
- `give(user, now)`: puts the user first in the queue (event `moved`). On an idle floor they are
  `assigned` and still have the 7 s claim window: a moderator cannot open someone's mic without
  them pressing PTT. To hand the floor over *now*: `give` then `cut`.
- `move(user, index)` reorders a queued user (index clamped); `remove(user)` drops a queued user
  (`dequeued`). Neither touches the speaker or the pending user (use `cut`).
- `set_limits(turn_limit, claim_limit)`: validated, applies to turns and claim windows that start
  afterwards; the running turn keeps its deadline.

## Implementation notes (slice 3, 2026-12-11): server messages
- Client messages: `cut`, `give {target}`, `move {target, index}`, `remove {target}`,
  `limits {turn?, claim?}` (seconds, > 0, at least one). Missing or invalid fields get `{"type":
  "error"}` and the connection stays open.
- Authorization: `Moderation.run` (`moderation.py`) allows only the main moderator and appointed
  moderators (`Roles.is_moderator`); anyone else gets `forbidden`, private to them, and nothing
  changes. Roles die with the connection, so powers do too.
- Events broadcast to everyone: `cut` (user = who lost the floor), `moved`, `dequeued`, `limits`
  (user = the moderator), plus the usual `assigned` when the floor passes on.
- `give` ignores a target who is not connected (never queue a ghost).
- Limits are per meeting (each room owns its floor); every snapshot carries `limits: {turn,
  claim}`. The environment values remain the defaults for new meetings.
- Naming: JSON uses `index`; internally `Command.position`, because a NamedTuple field called
  `index` shadows `tuple.index`.

## Implementation notes (slice 4, 2026-12-11): page controls
- The page's JavaScript moved out of `index.html` into ES modules served from `/static`
  (`app`, `state`, `meeting`, `render`, `moderation`, `ptt`), each function under 20 lines.
- Moderators (main and appointed) see a panel with "Take the floor away" and a limits form
  (turn / claim, prefilled and not overwritten while typing); the current limits are shown to
  everyone. Queue entries get up / down / remove buttons; connected people get "Give floor"; only
  the main moderator sees "Make moderator" / "Remove moderator".
- *Revised (ADR 0021):* the limits form was removed from the panel; the turn and claim limits are now chosen when the meeting is created.
- Hiding buttons is only UX: the server authorizes every message (slice 3).
- Buttons are blurred after a click so Space keeps meaning push-to-talk.
- 6 new E2E flows (appoint/revoke, cut, give, reorder/remove, limits, who sees what); verified
  visually in Chrome at phone width.
- Known gaps: no confirmation before cutting someone; a moderator's own "Give floor" is allowed
  (gives it to themselves); no way to hand over the main role.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Moderators only if set at call start (ADR 0001 idea) | Simple | A meeting may have nobody in charge | Replaced by this decision |
| First person to join is the moderator | No creation step | Accidental, easy to hijack | Creator should be explicit |
| Anyone can self-promote | No roles | Defeats the purpose | Moderation needs authority |

## Links
- Supersedes: moderator part of 0001
- Related: 0001, 0005, 0006
