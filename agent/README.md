# Aimee, the voice agent

`src/agent.py` is the LiveKit agent that the app invites to every meeting when `PTT_AGENT=Aimee` is set (ADR 0052). She
listens only to moderators and answers only when called by name (ADR 0053).

## Deploying
It runs on LiveKit Cloud in the same project as the app (`ptt-call`), as a code agent (not an Agent Builder one: those
do not accept code). `livekit.toml` binds this folder to it, so from here:

    lk agent deploy --yes --no-default-attributes .     # a new version
    lk agent status . ; lk agent logs .                  # is it running, what is it doing
    lk agent versions . ; lk agent rollback .            # go back

The Dockerfile comes from `lk agent dockerfile`; dependencies are pinned in `pyproject.toml` / `uv.lock`
(`livekit-agents` 1.9.2 and `livekit-plugins-silero`). The project's plan allows one cloud agent, so there is only this one.
Nothing here is covered by the app's tests.

## Hearing
Nothing reaches her until a moderator is on the air: in push-to-talk only the person holding the floor is heard
by anybody, so a moderator must hold the floor (or the microphones must be open) and say "Aimee, ...".

## History
`aimee_v1.py` is the first code version (greets on entering, answers anyone) and `builder-aimee-backup.json` is the
configuration of the Agent Builder agent that was deployed before 2026-12-13 08:00 UTC and was deleted to make room.

## If she does not load
`lk agent logs .` shows why. On 2026-12-13 it said `STT credit quota exhausted ... (429)` (`MaxGatewayCredits`): the project's
LiveKit Inference credits were used up, so no model could connect. Wait for the billing cycle, upgrade the plan, or give the
agent its own provider keys as secrets.
