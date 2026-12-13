# 0053 - The voice agent listens to moderators only, and only answers to her name

- Status: proposed
- Date: 2026-12-13

## Context
The owner wants Aimee (ADR 0052) to react only to moderators, and only when they say "Aimee" followed by a command, as
with Alexa ("Aimee, say hello" and she says hello).

## Decision
- **Who is a moderator** is known only by the app, so it puts it where the agent can read it: every LiveKit access token
  carries the participant attribute `role` (`main`, `moderator`, `participant`), and when a role changes the server
  updates the attribute through the LiveKit API (`Follower.tag` / `Gate.set_role`, best effort: a failure is logged and the
  meeting goes on). Clients cannot change their own attributes.
- **Who she hears:** the agent (`agent/src/agent.py`) starts linked to nobody and links its audio input to a moderator,
  switching to whichever moderator is the active speaker, and to nobody when there is no moderator. Audio from anyone else
  never reaches the model. This is agent code, deployed by the owner; the app does not enforce it.
- **The wake word** is in her instructions: stay silent unless the speaker says "Aimee", do the one thing asked, go
  quiet. It is the model following a prompt, not a keyword detector.
- **Her name is heard in two spellings.** People say it in English ("Amy", "Aimee") or the Spanish way ("Eimi"), and a
  transcription writes it as Amy, Aimi, Emi, Emmy, Ami... The prompt lists them, and a second guard in the agent checks
  each final transcription against a regular expression of those spellings (`WAKE`) and interrupts any reply to
  something that did not contain one. This is the "Alexa" approach: the words themselves decide, not only the model.
- No greeting: she has no `on_enter`.

## Consequences
- In push-to-talk only the floor holder is heard, so a moderator must hold the floor for Aimee to hear them.
- A realtime model can still answer something it should not: the wake word is as reliable as the prompt. A stricter
  version would gate her replies on the transcription containing "aimee".
- Everything a moderator says while linked goes to the model (cost and privacy), not just the commands.
- The agent folder is outside the app's tests; it was only checked against the installed `livekit-agents` API
  (`set_participant`, `unset_participant`, `linked_participant`), not run.

## Finding (2026-12-13)
A probe of the live system showed the deployed agent was still the first version (a second, steady audio track: the
office ambience of its background player, which `src/agent.py` does not have). That version listens to the first person
who joined and nobody else, which explains a moderator saying "Aimee, say hello" and hearing nothing back, while the app
did deliver her audio to the browser (bytes received and the audio element playing). Deploy `agent/src/agent.py`.

## Deployment (2026-12-13)
The agent that was live was an Agent Builder agent (it takes a configuration, not code), and the project's plan allows one
cloud agent, so it was backed up (`agent/builder-aimee-backup.json`), deleted, and `agent/` was deployed as a code agent
named Aimee in the same project (livekit-agents 1.8.8). First deploy crashed because the room was not joined before
`session.start` with a pinned participant; fixed with `await ctx.connect()`. Checked against the live project: the agent joins a
new meeting, shows state listening, and its log says it listens to the moderator ("probe", role main).
Not checked: a real spoken "Aimee, ..." and the reply, and the earlier errors "the model did not start speaking when asked" /
"gpt-live returned an error" seen in the Builder agent's logs for its greeting (model side, may persist).

## Second failure (2026-12-13, found in the agent log)
"Aimee does not detect the command": the log said `closing agent session due to participant disconnect`. By default the
session ends when the participant it listens to disconnects, and a moderator reloading the page or changing device
does exactly that, so after the first reconnection nobody was listening. Fixed with `close_on_disconnect=False` (and
`delete_room_on_close=False`), plus a guard so room events after a close do nothing. Verified: join, reload the page,
hold the floor and say "Aimee, saluda": she answers. A meeting created while there is no deployed agent never gets one
(the dispatch is lost): a new meeting, or a dispatch by hand, fixes it.

## Third finding (2026-12-13, from the agent log)
A transcription can split one request ("Eimi" / ", saluda"): the second piece has no name, so the guard interrupted her reply
(the bytes she sent were cut to a third). The guard now remembers when it last heard her name and lets what follows within 8 s
count. The log also showed "listening to nobody-yet" every 5 s: the agent re-pinned the same value each time her own
heartbeat attribute changed; it now acts only when the listened-to participant changes. Not fixed: the realtime model's
connection can fail ("LiveKit Inference Duplex connection error", seen once) and then her session closes; her tile goes
within 15 s (ADR 0054) but she does not come back by herself.

## Stop commands (2026-12-13)
So she never stays hooked to the conversation, a moderator can end the exchange: "Aimee, stop", "Aimee, para", "Gracias,
Aimee", "Eimi, cállate", "Aimee, quédate en silencio" (her name plus a word such as stop, silencio, cállate, gracias, thanks,
enough, basta, cancela; "para" and "ya" only as the last word, so "Aimee, dime la hora para mañana" is not a stop), and a bare
"gracias" / "stop" / "para" within 8 s of her name. It cuts what she is saying at once (`session.interrupt(force=True)`, even on a
partial transcription) and closes the 8 s window, so whatever comes next needs her name again. The prompt also tells her
to answer once and not ask follow-ups. Checked: the matching on 14 phrases and the guard's behaviour with a fake session.
**Not checked live**: the realtime model connection ("LiveKit Inference Duplex connection error", after 3 attempts) was failing
for every session when this was deployed, so a spoken stop could not be tried; cause unknown (not visible in the log; maybe
a quota or an outage of the provider).

## Superseded in part (ADR 0055)
The realtime model, the 8 s window and the bare "gracias" / "stop" are gone: every command needs her name.

## Links
- Related: ADR 0052, ADR 0011.
