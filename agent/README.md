# Aimee, the voice agent

`src/agent.py` is the LiveKit agent that the app invites to every meeting when `PTT_AGENT=Aimee` is set (ADR 0052). She
listens only to moderators and answers only when called by name (ADR 0053).

## Deploying
It runs on LiveKit Cloud in the same project as the app, as a code agent (not an Agent Builder one: those do not accept
code). Since 2026-12-14 that project is `Aimee` (`aimee-rf9xeejd`), in a different LiveKit account from the first one
(`ptt-call`), created to get fresh minutes (ADR 0065). `livekit.toml` binds this folder to it, so from here:

    lk agent deploy --yes --no-default-attributes .     # a new version
    lk agent status . ; lk agent logs .                  # is it running, what is it doing
    lk agent versions . ; lk agent rollback .            # go back

The Dockerfile comes from `lk agent dockerfile`; dependencies are pinned in `pyproject.toml` / `uv.lock`
(`livekit-agents` 1.9.2 and `livekit-plugins-silero`). The project's plan allows one cloud agent, so there is only this one. A new agent is created with
`lk agent create --project <alias> --region us-east .` (`us` is not a region code: the CLI only says "region is not available").
Nothing here is covered by the app's tests.

## How she works
She is not in the call. A moderator's browser hears "Aimee, <command>" and the app sends this agent into the room with the
command as the job's metadata (`ptt_call/agent_calls.py`, ADR 0057). She answers once and leaves; there is no speech-to-text
and nothing listens. Test it without a browser: connect to the meeting's WebSocket as its creator and send
`{"type": "aimee", "text": "saluda"}`.

## The three rules (ADR 0067, `AGENTS.md`)
Only when called; as few tokens and minutes as possible (`MAX_ANSWER_TOKENS`, `MAX_SECONDS`, the app's `GAP` and `MAX_CALLS`);
a natural voice in Spanish and English: `src/language.py` picks `es` or `en` from the command and the voice, the TTS language
and the answer's language follow (the test is `tests/test_agent_language.py`).

## History
`aimee_v1.py` is the first code version (greets on entering, answers anyone) and `builder-aimee-backup.json` is the
configuration of the Agent Builder agent that was deployed before 2026-12-13 08:00 UTC and was deleted to make room.

## If she does not load
`lk agent logs .` shows why. On 2026-12-13 it said `STT credit quota exhausted ... (429)` (`MaxGatewayCredits`): the project's
LiveKit Inference credits were used up, so no model could connect. Wait for the billing cycle, upgrade the plan, or give the
agent its own provider keys as secrets.
