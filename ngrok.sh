#!/usr/bin/env bash
# Runs the app and exposes it through ngrok. The URL is public and the app has no auth: Ctrl+C closes both.
set -euo pipefail
cd "$(dirname "$0")"

PORT="${PORT:-7000}"
set -a; source .env; set +a
: "${NGROK_AUTHTOKEN:?Set NGROK_AUTHTOKEN in .env}"

uv run uvicorn ptt_call.server:app --port "$PORT" &
server=$!
trap 'kill "$server" 2>/dev/null' EXIT

# The token goes through a file descriptor so it never shows up in `ps` (unlike --authtoken).
ngrok http "$PORT" --config <(printf 'version: "3"\nagent:\n  authtoken: %s\n' "$NGROK_AUTHTOKEN")
