# translate — turning the recorded audio into text an LLM can use (plan; the first version with OpenAI is built, see ADR 0088 and `transcript.md`; silence trimming and the LLM step are not)

Goal: after a call, every recorded voice becomes text, ordered in time and labelled with who spoke, so an LLM can
write notes, minutes or answers from it. Speech-to-text is called "transcription"; "translation" (one language into
another) is a separate, optional step at the end.

Facts below about Google or other services come from memory, not from reading their current docs: check the
limits and prices before building (the doc lookup tool was not available when this was written).

## What we already have
- `<code>/record/<time>-<person>.ogg` in the Bunny bucket: Opus audio, one file per microphone track, so **one file =
  one speaker**. With push-to-talk a person who speaks three times leaves three short files.
- The file name carries the person and the second the file started (`{time}`), which gives each word an absolute time.
- `<code>/notes.pdf` with the fact sheet (who came, how long) and the people's names; `data/<code>` is deleted after
  the archive (ADR 0087), so the S3 folder is the only copy.
- The rules of the project: never an always-on agent (Aimee rule 1), few tokens and minutes (rule 2), the bucket is
  private and the files hold real voices (consent).

## Pipeline
1. **Trigger.** When the call ends and the archive finished (`Archive._send`), a second step lists
   `<code>/record/`; if there is audio it queues a transcription job. Never inside the 0.5 s tick: it is a background
   task like the archive, and a failure is logged and can be run again by hand.
2. **Fetch.** Download each `.ogg` from Bunny (signed GET, like `s3_put.py`, no package).
3. **Transcribe** each file on its own with a speech-to-text service (options below). Ask for word or segment
   timestamps and for Spanish and English (people mix them).
4. **Merge.** Absolute time of a segment = file start time (from the name) + its offset. Sort everything by it, give
   every line the person from the file name. Join consecutive lines of the same person that are a few seconds apart.
5. **Save** next to the other files: `<code>/transcript.json` (segments: person, start, end, text, language) and
   `<code>/transcript.md` (readable: `[20:15:03] Ana: ...`, with the fact sheet on top).
6. **Use with an LLM.** Give the model the fact sheet, the notes and the transcript, and ask for what is wanted
   (summary, decisions, tasks with owners, questions asked). Keep prompts short and the answer capped (rule 2).

## Which speech-to-text
| Option | Good for us | Watch out |
|---|---|---|
| **Google Cloud Speech-to-Text v2** (Chirp models) | José's idea; Spanish and English, word times, Opus supported | Long audio through its batch API normally reads from **Google Cloud Storage**, not from Bunny, so we would copy each file to a GCS bucket (or send short clips inline / stream); needs a Google project and a service account |
| OpenAI transcription (Whisper family) | Simple: one HTTPS upload per file, accepts ogg | Per-file size limit (about 25 MB, enough for our clips); audio leaves to a third party |
| AssemblyAI / Deepgram | Take a URL or an upload, return timestamps, fast | Another vendor and contract |
| Whisper running on our own machine | Audio never leaves; no per-minute price | Needs a machine (GPU helps) and an extra dependency |

### Cost: Google vs OpenAI (prices read from both public pricing pages on 2026-12-14)
| Service | Price per audio minute | Notes |
|---|---|---|
| Google Speech-to-Text **V2, standard** (Chirp included) | $0.016 (first 500k min/month) | Answer right away; each request rounded up to 1 s |
| Google Speech-to-Text **V2, dynamic batch** | $0.003 | Cheapest; results can take up to about a day; reads audio from Google Cloud Storage |
| Google Speech-to-Text V1 | 60 min/month free, then $0.016 (with data logging) or $0.024 | Older API |
| OpenAI **gpt-transcribe** (current) | $0.0045 | One upload per file, answer right away |
| OpenAI gpt-4o-mini-transcribe / gpt-4o-transcribe / whisper-1 | $0.003 / $0.006 / $0.006 | Marked deprecated on the pricing page |

How many minutes a call produces: with push-to-talk only one person speaks at a time, so the audio to transcribe is
about the **speaking time of the call**, not people × length. That holds if a track exists only while the person
holds the floor; if tracks stay published between turns, each file spans the whole call and the minutes multiply by
the number of people (worst case below). Google bills each channel of a multi-channel request separately: our files
are stereo, so send them as mono.

| Scenario | Audio minutes | Google standard | Google dynamic batch | OpenAI gpt-transcribe |
|---|---|---|---|---|
| One 60-min call, ~45 min of speech | 45 | $0.72 | $0.14 | $0.20 |
| 20 such calls a month | 900 | $14.40 | $2.70 | $4.05 |
| Worst case: 20 calls × 60 min × 4 people | 4,800 | $76.80 | $14.40 | $21.60 |

The LLM step afterwards is small next to this: a 1-hour transcript is about 15k tokens, cents per call with a small
model.

Verdict: **OpenAI gpt-transcribe** is the better first choice for this project: 3.5× cheaper than Google's standard
recognition, no Google Cloud project or GCS copy, result at once, and it takes our `.ogg` clips directly. **Google
dynamic batch** is the cheapest per minute (one third less than OpenAI) and is worth it only if volume grows and
waiting up to a day plus the GCS step are acceptable. Quality in Spanish and mixed Spanish/English was not measured:
before deciding, run both on the same real recording and compare.

### Cutting the silences before sending (to pay for less audio)
Yes, and it is cheap to do: both services bill by the length of the audio sent, so every second of silence removed
is a second not paid. How much it saves depends on how much silence the files really hold, which is not known until
there is a real recording (push-to-talk already leaves little: a track exists mostly while somebody speaks; pauses
inside a turn are the part to cut). Saving = share of silence × the table above, e.g. 30% silence turns $0.20 per
call into about $0.14 (the 30% is a guess to be measured).

How:
1. Find the speech with `ffmpeg -af silencedetect` (or a voice-activity detector such as Silero VAD / webrtcvad,
   which are more exact but add a dependency). Pauses longer than about 0.6 s count as silence.
2. Keep every speech stretch with 0.2-0.3 s of padding on each side, so the first and last syllables are not clipped,
   and join them into one mono 16 kHz file (smaller upload; the price does not change with the format).
3. **Keep a map** `(position in the trimmed file -> position in the original)`. Without it the transcript times would
   drift and the merge by absolute time (pipeline step 4) would put lines in the wrong order.
4. Transcribe the trimmed file, convert every word time back through the map, then merge as before.

Cautions:
- Too aggressive a cut clips short words ("sí", "no") and makes the model guess: keep the padding and a low
  threshold, and compare the text with and without trimming on the same recording.
- Removing long silences also helps accuracy: Whisper-type models tend to invent text over silence.
- Speeding the audio up (e.g. 1.5×) would cut the price further but lowers accuracy and we have not checked how the
  service bills it: not recommended.
- It needs `ffmpeg` on the server (it is installed on this Mac; the Docker image would need it added).
- Do not delete the original `.ogg` files: the trimmed copy is temporary.
- Trimming *before saving* the `.ogg` was considered and not recommended: LiveKit Egress writes the file straight to
  the bucket, so we would have to either stream each track's raw audio to our server (WebSocket track egress; the
  server must be reachable by LiveKit and hold long connections) or download, trim and overwrite after the call.
  Either way the original voice is lost for good, the file no longer plays in real time, and the OpenAI cost is the
  same as trimming a temporary copy at transcription time. LiveKit's own recording minutes are billed on the track
  length either way. Revisit only if bucket storage ever matters (an hour of Opus is a few MB).

Recommendation: start with **one provider behind a small interface** (`Transcriber.transcribe(audio) -> segments`), so
changing from Google to another is one module. If Google is the choice, plan the extra step of copying audio to a
GCS bucket and write it into the ADR.

Because every file is one person, we do **not** need speaker identification (diarization); it would only matter for
a mixed recording.

## Future idea: a second copy without the silences (decided 2026-12-14, not built)
José wants to use this technique later to create **a silence-free copy of each recording**, kept next to the original
(never instead of it):
- Where: `<code>/record/trimmed/<same file name>.ogg`, plus `<same file name>.map.json` with the map from each position
  in the trimmed file to its position in the original, so any time can be converted back.
- How: the `ffmpeg` steps of the section above (detect speech, keep 0.2-0.3 s of padding, join, mono 16 kHz), run
  after the call ends as a background step like the archive; the original `.ogg` is left untouched.
- Why: the shorter copy is what gets sent to the speech-to-text service (it is billed by audio length), and it is also
  quicker to listen to. The original stays as the faithful record of the call.
- Before building: write ADR 0088 (or the next free number), measure the real saving on one recorded call, and decide
  who can read the trimmed copies. Not part of the first version of the transcription.

## What the LLM sees
```
Call: Reunión con cliente — 14/12/2026 20:15 — 1 h 02 min
People: Ana (moderador principal), Beto
Notes: <notes text>
Transcript:
[20:15:03] Ana: Buenas tardes, gracias por conectarse.
[20:15:09] Beto: Hola, ¿podemos empezar con el presupuesto?
```
- A 1-hour call is roughly 8-10k words (about 15k tokens): it fits one request; longer calls are summarised in
  parts and then joined.
- Ask the model to quote the time of anything it claims, so a person can check the audio.

## Translation (optional, last)
If José wants the text in another language, that is one more LLM call over the transcript (or the STT service's own
translation). Keep the original text; store the translated one as `transcript.<lang>.md`.

## Privacy and cost
- Sending voices to Google or any vendor is a decision for the people recorded: the recording notice should say that
  the call may be transcribed. Delete files from the vendor after the job.
- Cost is per audio minute transcribed plus LLM tokens; both grow with call length. A switch (off by default) and a
  per-call limit of minutes keep it under control.
- Credentials only in `.env` (`.env.example` gets the names), never in code.

## Steps (RED-GREEN-VALIDATE, ADR 0088 first)
1. ADR 0088: transcription of recorded calls (provider choice, consent wording, where the text is stored).
2. Pure parts with tests and a fake transcriber: parse the file name to person and start time, merge and sort
   segments, build `transcript.md`/`transcript.json`.
3. `Transcriber` interface and the first real provider; try it on one real recording from a call.
4. Hook after the archive; settings in `.env.example`; failures logged and re-runnable.
5. A small command or script that sends `transcript.md` + notes to an LLM and prints the minutes.

## Open questions for José
- Which provider: Google (needs a GCS copy step) or one that takes the file directly?
- Should the transcript be made automatically at the end of every recorded call, or only when a moderator asks?
- Language of the minutes: the call's language, or always Spanish?
- Who may read the transcript, and for how long is the audio kept after it exists?
