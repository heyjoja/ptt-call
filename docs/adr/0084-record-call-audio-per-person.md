# 0084 - Recording the audio of a call, one file per person, saved in Bunny Storage

- Status: accepted
- Date: 2026-12-14

## Context
José needs a whole call (for example with a client) saved as it happens so it can be transcribed later to make notes. First step: only save the audio, no processing. Each person must be a separate file so each voice can be processed on its own. The plan is in `s3Call.md`.

LiveKit Cloud Egress cannot write to our disk: it uploads to a bucket we own (S3, Google Cloud, Azure). José's storage is Bunny Storage; its endpoint (`https://de-s3.storage.bunnycdn.com`) is Bunny's S3-compatible API, where the access key is the storage zone name and the secret its password. Checked from the developer machine with signed requests: write, read and delete all worked, with the bucket in the path and as a subdomain. Not yet checked: that LiveKit's servers accept this endpoint.

## Decision
- **Egress to Bunny.** Recording uses LiveKit Egress audio-only, one request per person, uploading straight to Bunny through the S3 settings. The egress joins the room as a participant of kind `EGRESS`; it is not an agent, so it does not touch Aimee's rules (ADR 0067) nor the single cloud-agent slot.
- **Folder (changed by ADR 0086: it is `<code>/record/`, inside the meeting's own folder, and `PTT_RECORD_PREFIX` no longer exists).** Files go under a `record` folder: `record/<meeting code>/<time>-<person>.ogg`. The first folder name comes from `PTT_RECORD_PREFIX`. The folder of a recording is always the meeting code itself, the same one that names `data/<code>/` (José: one standard, no prefixes or variations).
- **Who starts it.** Only a moderator, with a button; never automatic. Everybody sees a fixed "Recording" notice while it runs and a notice when someone joins during it.
- **Configuration.** `PTT_RECORD_S3_ENDPOINT`, `_REGION`, `_BUCKET`, `_ACCESS_KEY`, `_SECRET` and `PTT_RECORD_PREFIX` in `.env` (names in `.env.example`, values never committed). If any is missing, recording is off and the button is hidden.
- **Only saving.** No transcription, no processing, and the app does not serve the files: they are read from the bucket. Retention is a lifecycle rule in the bucket.

## Consequences
- Recording people needs their consent; the notice is the minimum, saying it aloud is the moderator's job.
- With push-to-talk the microphone track exists only while a person holds the floor, so a person's recording must follow their track (start with everyone present and again for whoever joins). This is the main complexity of one file per person.
- Egress minutes grow with the number of people; one mixed file would be cheaper and is a change in one module.
- A restart of the server forgets that a recording was running (not saved in SQLite); the egress stops when the room closes.
- If LiveKit refuses Bunny's endpoint, the fallback is another S3 bucket (for example Cloudflare R2) or streaming the audio to our server and uploading it to Bunny ourselves.
- Tried for real (2026-12-14): a test room with one audio track (a tone published with `lk`), a track egress started from Python with `DirectFileOutput` and `S3Upload` (`force_path_style=True`) pointed at Bunny. LiveKit accepted the endpoint, went ACTIVE, and after stopping it the file `record/<room>/<time>-<identity>.ogg` was in the bucket next to a small `<egress id>.json` that LiveKit writes (opus, 48 kHz, 2 channels, the 12.7 s that were recorded). The test files were deleted afterwards. Note: `file_results` of the finished egress came back empty; the bucket is the proof, not that field.
- Built (2026-12-14): a round button next to the share-link button (a dot, `record.js`) that a moderator presses to start and stop; while it records the dot blinks red for everybody (disabled for non-moderators, who see "This call is being recorded" as its tooltip). The page message is `record` with `on`; the server answers everybody with a `recording` message whose snapshot has `recording` and `can_record` (storage configured). Without the five `PTT_RECORD_S3_*` settings the button is hidden.
- Everybody is told in words as well: a message over the call says who started it ("Ana started recording this call", "You started…"), a person who arrives while it runs is told once ("This call is being recorded"), and when it stops everybody is told. Only moderators can start or stop it: the server refuses anybody else (checked in Chrome with a second person forcing the button: the recording went on) and the button is disabled for them.
- How: `Recorder` (`recording.py`) looks at the room's microphone tracks on every tick while it records and asks `LiveKitRecordings` (`recording_livekit.py`) for one track egress per new track, so each person's voice is a separate file and a person who speaks twice leaves two files. It is polling, not webhooks: up to half a second at the start of a turn can be missed. A track that fails to start is not retried (a shortcut, noted in the code). Voice agents and screen-share audio are not recorded. Stopping asks LiveKit to end each egress.
- Tests are written (`tests/test_recording.py`, `tests/test_recording_config.py`) but were not run, per José's rule of running tests only when he asks. Not checked in a real call yet.
