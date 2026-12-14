# 0067 - Aimee: three rules that are never broken

- Status: accepted
- Date: 2026-12-14

## Context
José set three rules as "super important and never breakable" for Aimee: (1) she is never active 100% of the time, only when called; (2) be as responsible as possible with token use; (3) find a voice that fits Spanish and English naturally. They are in `AGENTS.md` so every agent working here follows them.

## Decision
1. **Only when called.** Kept as ADR 0057 built it: no dispatch in tokens or rooms (a test, `test_a_token_never_sends_the_voice_agent_into_the_room`, guards it), she answers one command and leaves, and her always-visible card (ADR 0066) says "on standby", not "listening".
2. **Few tokens.** The agent runs `openai/gpt-4.1-mini` with a prompt of about 310 characters, `max_completion_tokens` of 120 (`MAX_ANSWER_TOKENS`), no chat history, no tools, no speech-to-text, no voice activity detection; the command is cut at 300 characters; the job has a hard limit of 25 s (`MAX_SECONDS`, was 45); the app keeps its 8 s pause between calls and now a budget of 30 calls per meeting (`MAX_CALLS`, in memory, reset when the server restarts; the 31st call is ignored without a message). The language is found with a word count (`agent/src/language.py`), not with a model call.
3. **Natural voice.** The answer is written in the language of the command, and the voice and the TTS language follow it: Spanish uses Daniela (`es-MX`, calm Mexican female) and English uses Jacqueline (`en-US`), both Cartesia Sonic 3 through LiveKit Inference, with `language="es"` or `"en"` set. A voice recorded in one language reads the other with a foreign accent, so two native voices were chosen instead of one for both.

## Consequences
- Not heard by the author of this change: I can only check that audio reaches a listener (about 3 to 4 seconds in both languages, no errors), not how it sounds. José should listen and say if he prefers another voice. Candidates in LiveKit Inference: Cartesia `sonic-3.5` or `sonic-3.6` (newer), Gradium Alicia or Jacobo (`es-ES`), Inworld Diego (`es-MX`), or one multilingual voice for both languages if one voice matters more than the accent.
- The two voices make Aimee sound like two different people depending on the language.
- A command that mixes languages, or has no clue (a name only), is answered in Spanish.
- The call budget is a guess; 30 answers a meeting may be too few or too many.
