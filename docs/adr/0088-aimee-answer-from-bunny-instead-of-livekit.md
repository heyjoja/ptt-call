# 0088 - Aimee's answer played from Bunny instead of LiveKit (not built)

- Status: proposed
- Date: 2026-12-14

## Context
José's worry: with 30 people in the meeting, LiveKit sends Aimee's voice to all 30, so a one-minute answer would be billed as 30 minutes. Idea: the agent saves one audio file in Bunny Storage and every browser plays it from there, not from LiveKit.

## Findings (LiveKit Cloud pricing, checked 2026-12-14)
- **WebRTC minutes are per connected participant, not per audio stream.** 30 people in the room are 30 participant-minutes for every minute they stay, whether Aimee speaks or not. Her voice adds nothing to that, and playing it from Bunny would not remove it.
- **Agent session minutes** ($0.01/min after the plan's included minutes) are one agent per call, about 25 s at most (`MAX_SECONDS`), however many people listen. The agent must still join a room to run, so this stays with the Bunny idea too.
- **The only part that grows with listeners is downstream data transfer**, billed per GB ($0.12/GB after 250 GB on Ship, 50 GB on Build). A 25 s Opus answer is about 100 KB; to 30 listeners about 3 MB, roughly $0.0004 per call. At the 30-call budget (`MAX_CALLS`) that is about $0.01 per meeting, and inside the included GB it is free.
- So the change would save almost nothing, and it would add: the agent needs S3 credentials and a way to tell the server where the file is (the agent leaves seconds after speaking), a private-bucket signed GET URL for every listener, a late start (the answer is generated, uploaded, then downloaded, instead of streaming), and a new audio path that bypasses the speaking pulse, the mute/stop logic (`aimee_stop` removes the agent from the room) and people who joined after the call.

## Decision
Not built. Kept as `proposed` until José confirms. If the bill really shows Aimee as the cost, the first thing to read is the LiveKit dashboard's usage split (agent session minutes, WebRTC minutes, data transfer), because the cause is more likely the participants' connected minutes or agent minutes from earlier always-on dispatch (ADR 0057) than her voice.

## Consequences
- No code change; the three rules of ADR 0067 are untouched.
- If it is built anyway: the agent skips publishing audio and uploads the TTS file, the server hands out signed URLs, and the page plays them; `aimee_stop` would need a message to the pages too.
