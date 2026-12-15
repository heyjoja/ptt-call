# 0089 - Transcribing the recorded audio of a call with OpenAI, saved as transcript.md

- Status: accepted
- Date: 2026-12-15

## Context
José wants the recorded calls turned into text so a language model can write notes from them (plan and price comparison in `translate.md`, log in `transcript.md`). The audio is already in the bucket, one file per microphone track (ADR 0084, 0086).

## Decision
- **Provider.** OpenAI speech to text, model `gpt-transcribe` (about $0.0045 per audio minute, read on 2026-12-14), chosen over Google Speech-to-Text (dearer, needs a copy to Google Cloud Storage) and over a LiveKit agent (a $0.01 per minute agent session on top, and an always-listening agent against Aimee's rules). It sits behind `openai_stt.py`, a single function, so another service or a local Whisper can replace it.
- **Settings.** `OPENAI_API_KEY` (empty = transcription off, the audio is only kept) and `PTT_TRANSCRIBE_MODEL` in `.env`.
- **When.** When a meeting ends, after its files are uploaded (ADR 0086), `Archive` waits 10 s for LiveKit to finish writing the audio, then `transcribe_call` lists `<code>/record/`, downloads each `.ogg`, sends it to the service (three at a time, at most 200 files, files under 1 KB skipped) and writes `<code>/transcript.md` and `<code>/transcript.json`. A failure is logged and never touches the meeting. A meeting nobody recorded has no transcript.
- **By hand, for any meeting:** `set -a; source .env; set +a; uv run python -m ptt_call.transcribe_call <code>`.
- **Format.** A header (title or code, date, duration, people, in Spanish like the fact sheet), then one line per stretch of speech, `[HH:MM:SS] Person: text`, in time order. The time of a line is the moment its file started (the file name carries it, in UTC, shown in the server's time zone); turns of one person at most 8 s apart are one line. One file is one person, so nobody has to be told apart.
- **No new dependency:** the service and the storage are called with the standard library.

## Consequences
- Recorded voices go to OpenAI as soon as a key is set: the recording notice should say that the call may be transcribed (not changed yet).
- The service answers one text per file: a line is placed at its file's start, so inside a very long file there are no inner times. With push-to-talk each turn is its own short file, which is the normal case.
- The service reports the billed seconds (`usage.seconds`); the code does not store or add them up yet, and a minimum charge per short file was not checked.
- Silence trimming (`translate.md`) is not built: the audio is sent as recorded.
- Tried for real (2026-12-15): two synthetic Spanish voices uploaded by hand and transcribed with the command above (two lines, the right text, the right order); and then the whole path in the running app with Chrome playing a recorded voice as its microphone: record button, hold to talk, end the meeting, and about 40 s later the bucket held the audio, `notes.pdf`, `transcript.md` and `transcript.json` (the synthetic voice looped, so the text repeats its start). Test files were deleted. Tests are written (`tests/test_transcript.py`) but were not run. Not checked: a real conversation with two people and real microphones, many turns, or a service failure.
