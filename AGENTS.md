# AGENTS.md

Single source of truth for every AI agent working in this repo (Claude Code, Codex, etc.).
`.claude/CLAUDE.md` imports this file; edit rules here, not there.

## Project
ptt-call — push-to-talk calling. (Fill in stack, commands and layout as they are decided.)

## Commands
- Tests + coverage: `uv run pytest`
- Browser E2E (needs Google Chrome; the audio flows also need `brew install livekit`, otherwise they are skipped): `uv run pytest -m e2e --no-cov` (excluded from the default run).
- Audio by hand: set `LIVEKIT_URL`, `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` in `.env`, then run a local server with `livekit-server --bind 127.0.0.1 --node-ip 127.0.0.1 --keys "$LIVEKIT_API_KEY: $LIVEKIT_API_SECRET"` (URL `ws://localhost:7880`; secret of 32+ characters). A phone through ngrok needs LiveKit Cloud credentials instead (ADR 0011).
- Saved meetings: each one lives in `data/<code>/chat.sqlite` (the people, the polls: question, options and anonymous ballots, never who voted for what, and the meeting notes) and `data/<code>/whiteboard.sqlite` (the shared drawing) and `snapshots/` (pictures taken from the spotlight, ADR 0063) (`PTT_DATA_DIR`, empty = memory only; the folder holds real names and pictures of people, never commit or share it). Delete a folder to forget a meeting. Restart the server after any Python change: static files reload, Python does not. The page also installs a service worker that keeps its own copy of the app files (versioned by a hash of the files, so a change is picked up on the next load or two); if the page looks stale while developing, reload twice or use DevTools > Application > Service Workers > Unregister.
- Meeting files in S3: with the five `PTT_RECORD_S3_*` settings (Bunny Storage, S3 API) a moderator can record the call and, when a meeting ends, its pictures, whiteboard (SVG) and notes (PDF) are saved: `<code>/*`, `<code>/whiteboard.svg`, `<code>/notes.pdf` and the audio in `<code>/record/` (ADR 0084, 0086). With `OPENAI_API_KEY` set, a recorded meeting also gets `<code>/transcript.md` (ADR 0089; by hand: `set -a; source .env; set +a; uv run python -m ptt_call.transcribe_call <code>`). Once everything is in S3 the meeting's `data/<code>/` folder is deleted (ADR 0087). Never commit the settings; keep the bucket private.
- Voice agent: set `PTT_AGENT=<agent_name>` (for example `Aimee`) in `.env` and restart the server to have that LiveKit agent join every new meeting (ADR 0052).
- In a container: `docker build -t ptt-call .`, then `docker run -p 7000:7000 -v ptt-data:/data --env-file <(grep -E '^(LIVEKIT_|PTT_)' .env) ptt-call` (saved meetings go to the volume; do not pass the whole `.env`: it holds the ngrok token) (ADR 0056).
- Lint / types: `uv run ruff check . && uv run mypy src tests`
- Run the demo: `uv run uvicorn ptt_call.server:app --port 7000 --reload`, open http://localhost:7000 in two tabs.
- Phone access: run `./ngrok.sh` (starts the app and the tunnel; details below), or by hand: fill `NGROK_AUTHTOKEN` in `.env` (never commit it), then `set -a; source .env; set +a; ngrok http 7000 --config <(printf 'version: "3"\nagent:\n  authtoken: %s\n' "$NGROK_AUTHTOKEN")` (the agent does not read the env var by itself; the config goes through a file descriptor so the token never shows up in `ps`, unlike `--authtoken`). Always use this env var; never `ngrok config add-authtoken` or a token in files. The URL is public and the app has no auth: close the tunnel when done.

## Read first
- `consciousness.md` — project consciousness: purpose, principles, and decisions-in-progress. Always write it in English, even if the conversation is in Spanish.
- `docs/adr/` — Architecture Decision Records. Code must not contradict an accepted ADR.
  Copy `docs/adr/0000-template.md` to `NNNN-title.md` for any non-trivial architectural change.

## Always document in `docs/adr/`
- Every idea we discuss and every change we make (architecture, patterns, dependencies, scope, direction) MUST be recorded as an ADR — including ideas still being considered (`Status: proposed`) and ideas rejected (`deprecated`, with the reason).
- Write or update the ADR before or together with the change, never after the fact. Superseded decisions get a new ADR that links back; never delete old ones.
- Also reflect the outcome in `consciousness.md` (Log / Open questions).

## Documentation language
- All documentation is written in English — ADRs, `consciousness.md`, `CHANGELOG.md`, `AGENTS.md`, READMEs, code comments — no matter which language the user speaks or writes in. Reply to the user in their language; document in English.

## Entering screen
- While someone enters a meeting the page shows an announce pill (Construct Design) with a random phrase for 4 seconds (ADR 0126). The phrases are templates x things in `src/ptt_call/static/phrases_en.js` and `phrases_es.js` (over a thousand each; `tests/test_phrases.py` checks it). The old `animation/loading.html` is gone. The shared E2E server sets `PTT_LOADING_ANIMATION=0` to keep the suite fast; `tests/e2e/test_entering.py` runs its own server with it on.

## Text the person reads
- Every visible text is a message in `src/ptt_call/static/lang_en.js` and `lang_es.js` (same keys). In the page use `data-i18n` or `data-i18n-attr`; in code use `t("key", {values})`. `tests/test_i18n_files.py` fails if the files drift, a key is missing or unused, or text is left outside the messages. Never put words in a CSS class or CSS `content`.

## Aimee: three rules that are never broken (ADR 0067)
1. She is never active 100% of the time: she runs only when she is called, answers once and leaves. Nothing may put her in a call by itself (no dispatch in tokens or rooms, no always-on listening, no idle session). Her card may always show, but it must not say she is listening.
2. Spend as few tokens and voice minutes as possible: a small model, a short prompt, a capped answer (`MAX_ANSWER_TOKENS`), a hard time limit (`MAX_SECONDS`), a pause between calls (`GAP`) and a budget of calls per meeting (`MAX_CALLS`). Any change that makes a call cost more needs the owner's approval and an ADR.
3. Her voice must sound natural in Spanish and in English: the answer, the voice and the accent follow the language of the command (`agent/src/language.py`).

## Rules
- Follow the global quality gates, TDD (RED-GREEN-VALIDATE), and security rules.
- Every behaviour/config/docs/dependency change updates `CHANGELOG.md` in the same commit.
- No secrets in code; use environment variables and keep `.env.example` current.
