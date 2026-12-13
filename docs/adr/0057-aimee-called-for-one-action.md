# 0057 - Aimee is called: one call, one action, one answer

- Status: accepted
- Date: 2026-12-13

## Context
Aimee sat in every meeting from the moment it was created (the token dispatched her), so LiveKit billed agent minutes for
every meeting, spoken to or not: about 1000 minutes were used without anybody using her. The owner's rule: the agent runs only
when called, one call, one action, one answer.

## Decision
- **She is not in the call.** Tokens no longer dispatch her (supersedes that part of ADR 0052). A meeting with no call has no
  agent and no minutes.
- **Her name is heard on the moderator's device**, not by the agent: while a moderator's microphone is live, the browser's own
  speech recognition (`static/aimee.js`; Chrome, Edge, Safari; not Firefox) looks for "Aimee" (Amy, Eimi) followed by a command.
  This costs nothing and runs only while that microphone is on.
- **One call**: the command text goes to the server (`aimee`, up to 300 characters). Only a moderator may send it (a participant
  gets `forbidden`); empty commands, a call while she is still answering, and a second call within 8 s are ignored
  (`agent_calls.py`). The server dispatches the agent through the LiveKit API with the command as the job's metadata.
- **One action, one answer**: the agent (`agent/src/agent.py`) joins, runs the language model once on the command, speaks the
  answer, and leaves. No speech-to-text, no listening, no turn detection, a hard 45 s limit.
- **Stop**: "Aimee, stop / para / gracias, Aimee" (always with her name) sends `aimee_stop`; the server removes every agent from
  the room, which cuts her off at once. A loose "stop" does nothing.
- She is listed with the people (ADR 0054) only while her job runs, a few seconds.

## Consequences
- Cost per call: a few seconds of agent time, one model call and one spoken answer; nothing between calls.
- A moderator on a browser without speech recognition (Firefox) cannot call her; there is no typed fallback yet.
- Recognition is in the UI language only (Spanish or English), not both at once.
- Hearing the command depends on the moderator holding the floor (or open microphones).
- Checked live: no agent and no LiveKit room before a call; an empty command ignored; a participant's call refused; a moderator's call
  sent the agent in (2.6 s), it received the command, and left 5 s later. The answer itself was not heard: LiveKit Inference
  still refused the model (credits). The browser recognition was checked only on the regular expressions, not with a microphone.

## Links
- Supersedes: ADR 0055 (the always-listening pipeline) and the dispatch in ADR 0052. Related: ADR 0053, 0054.
