# 0055 - Aimee costs almost nothing until she is called; every command carries her name

- Status: accepted
- Date: 2026-12-13

## Context
Aimee used a realtime speech-to-speech model (`openai/gpt-live-1`) that listens, thinks and talks on everything the linked
moderator says, so it consumes LiveKit Inference credits all the time. The owner's rules: she stays in the call (she is
absent only if she could not start), she is not always "listening" with the expensive model, she is activated by being
called, and every command is "Aimee" + the command, never a loose word: somebody saying "stop" must not cut her off in the
middle of something important.

## Decision
- **A pipeline instead of the realtime model** (`agent/src/agent.py`): speech-to-text (`deepgram/nova-3`) hears the
  linked moderator; the language model (`openai/gpt-4.1-mini`) and the voice (`cartesia/sonic-3`) run only for a turn.
  `Aimee.on_user_turn_completed` raises `StopResponse` unless the turn contains her name, so the model and the voice are
  never called for anything else. Speech-to-text still runs while a moderator talks: it is the cheap part, and in
  push-to-talk audio only flows while somebody holds the floor.
- **A command is always her name plus the command.** The loose-word rule of ADR 0053 (a bare "gracias"/"stop" within 8 s
  of her name) is removed. A stop is "Aimee, stop", "Aimee, para", "Gracias, Aimee", "Aimee, quédate en silencio"; the clear
  stop words (stop, silencio, cállate, gracias, thanks, enough, basta...) count next to her name, and "para"/"ya" only as the
  last word. A stop interrupts her at once (even on a partial transcription) and is not answered.
- **Nothing else interrupts her**: `allow_interruptions=False`, so chatter, or somebody saying "stop" alone, cannot cut her.
- **She does not leave the call.** `close_on_disconnect=False`, no exit paths. The app lists her only while the agent is in
  LiveKit and its heartbeat runs (ADR 0054): a session that could not start has no heartbeat, so she is absent.

## Consequences
- Speech-to-text is on while a moderator talks; truly zero cost would need wake-word detection on the device.
- The realtime path is gone: a slightly longer reply time (three steps instead of one).
- Found while deploying: LiveKit Inference refused every connection with `STT credit quota exhausted ... MaxGatewayCredits`
  (and earlier "Duplex connection error"). Aimee cannot load until the project's credits renew, the plan is upgraded, or
  the agent uses its own provider keys. The owner's tests and mine (about thirty sessions) used part of them.
- Pinned to livekit-agents 1.9.2 with livekit-plugins-silero; deployed code was only checked offline (the stop matching and
  the construction of the pieces), not by voice, because of the quota.

## Links
- Supersedes: ADR 0053's stop commands without her name, and its realtime model. Related: ADR 0052, 0054.
