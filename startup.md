# startup.md — What would ptt-call do for startups?

**Date:** 2026-12-15 · **Status:** assessment (ADR 0125, proposed). Market size, competitors' prices and willingness to pay were
**not** researched: everything below is a product judgement to test with real teams, not a fact about the market.

## Verdict
The sharpest fit is not "a video-call tool for startups" (that is crowded). It is **meetings where order and time matter**: the
floor control, turn timer, agenda, secret polls and an assistant that is only called when needed are unusual, and a small team
feels them at once. I would aim at three uses, and ignore the rest.

## Three uses, and what each needs
### 1. Daily stand-up and team rooms
One person at a time, a timer per turn, then out. Already close: turn limit, agenda, notes.
- **A permanent team room** (a fixed link, not a code per meeting; today the meeting is forgotten when it ends, ADR 0087).
- **Talk-time balance**: the floor already knows who held it and for how long; show it after the meeting ("Ana 9 min, Luis 1 min").
  Cheap, and nobody else has it as a first-class view.
- **Action items**: take the notes and the transcript (ADR 0089) and list "who does what by when", sent to where the team already
  lives (Slack, Notion, Linear, email). One outgoing webhook beats five integrations.

### 2. Pitches and demo days
Many founders pitch to a few investors, in turns, with questions.
- **Pitch mode**: a fixed time for the pitch, then a Q&A queue; a visible countdown for everybody.
- **Investor poll**: the secret poll (ADR 0073) as a private score after each pitch, results to the organizer only.
- **Deck and demo**: screen sharing exists; add a PDF viewer that the presenter drives.
- **Guest link without an account**: this is a strength today (no sign-up); keep it for guests, and add sign-in only for the
  organizer.

### 3. Customer interviews
The founder talks to a customer and records it; the value is in what is learned afterwards.
- **Timestamped markers**: one key to mark "important" while talking; the transcript then shows them as highlights.
- **Consent line**: a short notice at join that the call is recorded, and a log that the person saw it.
- **Interview summary**: Aimee-style on demand, after the call, on the transcript only (one call, one answer; ADR 0067).

## What every use shares (build once)
1. **Accounts for the organizer, not for guests**: a workspace, a list of its meetings, who owns the recordings.
2. **Calendar**: an `.ics` invite with the link, and recurring rooms.
3. **Outgoing webhook and a small API**: "meeting ended" with the notes PDF, transcript and recording links.
4. **Own storage choice**: the files already go to the customer's S3-compatible bucket (ADR 0084, 0086), which is a selling point
   for a startup with data worries; make it a setting per workspace.

## What I would not do
- Not compete on video quality, backgrounds or 100-person webinars.
- Not add chat, a task board or documents: Slack, Notion and Linear own those, and the webhook covers them.
- Not make Aimee always on; the three rules of ADR 0067 stay.

## Blockers
- **Billing and cost**: LiveKit charges per connected person-minute (ADR 0088); a free tier needs a cap per workspace.
- **Recording consent** differs by country; the consent line is a minimum, not legal cover.
- **One process, no accounts** today: a workspace needs a database, sign-in and a deployment that is not one container.

## Smallest first step
Talk-time summary after the meeting plus a "meeting ended" webhook with the notes PDF. It uses data the app already has and
shows in a day whether a team cares. If nobody does, the rest is not worth building.

## Not checked
No startup has used it. Whether teams want half-duplex meetings at all is the main open risk (see `against.md`).
