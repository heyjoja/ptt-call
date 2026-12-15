# transcript — what a transcribed call looks like, and the log of our tests

Working file for the transcription of recorded calls (plan in `translate.md`). We fill it in as we go: the format
first, then one entry per test. **Never paste the content of a real call here** (names, client talk): real
transcripts stay in the private bucket as `<code>/transcript.md`; this file only holds the format, the settings and
what we learned.

## Settings (in `.env`, names in `.env.example`)
| Variable | What |
|---|---|
| `OPENAI_API_KEY` | OpenAI key for the transcription. Empty = transcription off. Never in code, never committed. |
| `PTT_TRANSCRIBE_MODEL` | Model used, `gpt-transcribe` by default (about $0.0045 per audio minute, read 2026-12-14). |

The audio comes from `<code>/record/<time>-<person>.ogg` in the bucket (ADR 0084, 0086); one file is one person.

## Format of `<code>/transcript.md` (planned)
```
# Transcript — <title> — <date> — <duration>
People: Ana (moderador principal), Beto

[20:15:03] Ana: Buenas tardes, gracias por conectarse.
[20:15:09] Beto: Hola, ¿podemos empezar con el presupuesto?
```
- One line per stretch of speech, ordered by absolute time (file start time + offset inside the file).
- Consecutive lines of the same person a few seconds apart are joined.
- Next to it, `<code>/transcript.json` with person, start, end, text and language for each stretch.

## Test log
Fill one row per try: what was sent, what came out, what it cost, what was wrong.

| Date | Audio (length, language) | Model | Cost | Result / problems |
|---|---|---|---|---|
| 2026-12-15 | 2 synthetic Spanish voices, ~8 s each, uploaded by hand | gpt-transcribe | ~$0.001 | Both texts exact, right person and order. Service reports billed seconds in `usage.seconds` (8 for an 8 s file). |
| 2026-12-15 | Whole path in the app: Chrome playing a recorded Spanish voice as the mic, record, hold to talk 16 s, end call | gpt-transcribe | ~$0.002 | `transcript.md` and `.json` appeared ~40 s after the end; text right, the looping voice repeats its start. Real two-person call still to try. |

## Things to check on the first real recording
- [ ] Spanish quality with the real microphones, and with Spanish mixed with English.
- [ ] Whether the service rounds each short file up to a minimum charge (push-to-talk makes many short files).
- [ ] How many minutes a call really produces (is a track published only while a person holds the floor?).
- [ ] How much silence a recording holds, to know what trimming it would save (`translate.md`).
- [ ] Names and technical words that come out wrong, to see whether a vocabulary hint helps.

## Decisions taken so far
- 2026-12-14: first provider is OpenAI (cheapest simple option; no Google Cloud copy step, no agent session). It stays
  behind one small interface so it can be swapped for a local Whisper or another service.
- 2026-12-15: built (ADR 0089). The key is read from `.env`; after a recorded meeting ends the audio is transcribed and `<code>/transcript.md` is saved. A transcript can also be made by hand with `python -m ptt_call.transcribe_call <code>`.
