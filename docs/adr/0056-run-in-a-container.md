# 0056 - The app runs in a container (Dockerfile)

- Status: accepted
- Date: 2026-12-13

## Context
The demo ran only from a developer's shell (`uv run uvicorn`, `ngrok.sh`). Plan.md lists "no container" as a production gap
(milestone 6). The owner asked for the project to run from a Dockerfile.

## Decision
- A `Dockerfile` at the root builds the app on `ghcr.io/astral-sh/uv:python3.13-bookworm-slim`: dependencies from `uv.lock`
  (`--locked --no-dev`) in their own layer, then `src/` and `animation/` (the entering screen is read from `/app/animation`).
  It runs `uvicorn ptt_call.server:app` on port 7000 as an unprivileged user (uid 10001) with a `HEALTHCHECK` on `/`.
- **Nothing secret is in the image**: `.dockerignore` leaves out `.env`, `data/`, tests, docs and the agent; LiveKit keys and the
  `PTT_*` settings come at run time. Do not pass the whole `.env` unless you want the ngrok token inside the container:
  pass only `LIVEKIT_*` and `PTT_*`.
- **Saved meetings** live in the volume `/data` (`PTT_DATA_DIR=/data`; the app runs from `/srv`, where the relative `data` of
  `.env.example` is a link to it, so either value works). The folder holds real names (ADR 0030): a named volume, never shipped.
- The voice agent (`agent/`) has its own Dockerfile and runs on LiveKit Cloud; it is not part of this image.

## Consequences
- Build: `docker build -t ptt-call .`. Run: `docker run -p 7000:7000 -v ptt-data:/data --env-file <(grep -E '^(LIVEKIT_|PTT_)' .env) ptt-call`.
- Still one process with meetings in its memory (plan.md): running several containers behind one address is not supported.
- Checked by building it and running it: healthy, page, static files and the entering animation served, a meeting created and
  its two SQLite files (0600) written into the volume as the unprivileged user. Not checked: a call with audio from the container,
  or other platforms (built for this Mac's architecture only).

## Links
- Related: ADR 0030 (saved meetings), ADR 0012 (LiveKit Cloud).
