# 0065 - Aimee moves to a new LiveKit project

- Status: accepted
- Date: 2026-12-14

## Context
The first project (`ptt-call`) had used up its LiveKit Inference credits (`credit quota exhausted`, ADR 0055 and `agent/README.md`), so Aimee could not answer. José created a new project, `Aimee` (`aimee-rf9xeejd`), in another LiveKit account to get minutes again.

## Decision
- The app (`.env`: `LIVEKIT_URL`, key and secret) and the agent now both use the new project. Audio, tokens and Aimee all live there; the old project keeps its old agent (`CA_bksySwkc42RW`), untouched and unused.
- The agent was created again with `lk agent create --project aimee --region us-east`, as a code agent from `agent/` (same code, same name `Aimee`), and `agent/livekit.toml` now points to the new project and agent (`CA_N28j7VJcpLY2`).
- The new project had cloud agents disabled by default for the region code `us`; `us-east` works. It allows one agent.

## Consequences
- Checked: the agent registers as `Aimee`, a call from a meeting dispatches it, it receives the command and joins as a guest, and the logs show no credit error. Not checked: hearing her answer, or speech recognition with a real microphone.
- Anything that stored LiveKit data in the old project (rooms) is gone for the app; meetings themselves are unaffected (they are saved in `data/`).
- Secrets stay in `.env` only; this record holds none.
