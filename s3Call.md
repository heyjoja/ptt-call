# s3Call — saving the audio of a call (plan, nothing built yet)

Goal: a moderator can record a call, one audio file per person, saved in a
bucket we own, so it can be transcribed later (e.g. a client call → notes).

## What LiveKit gives us (checked in the docs)
- **Egress** is included in LiveKit Cloud; no extra service to deploy.
- On Cloud, egress **cannot write to our disk**. It uploads to a bucket we
  configure: S3 (or any S3-compatible: Cloudflare R2, Backblaze, MinIO), Google
  Cloud Storage or Azure Blob. A request with no storage fails.
- Audio-only egress is billed cheaper than video. Per-participant audio uses a
  `MediaSource` with `AudioConfig` and no video selector (the older equivalent:
  Track egress, one request per audio track, output `.ogg`).
- Egress joins the room as a participant of kind `EGRESS`; it is not an agent, so
  it does **not** use the single cloud-agent slot and does **not** break Aimee
  rule 1 (she is untouched).

## Decisions already taken (José)
1. Start/stop: **moderator button** (not automatic).
2. Format: **one track per person**.
3. Storage: Bunny Storage through its S3-compatible API (checked with signed requests from this machine), folder `record/<code>/`. Env names: `PTT_RECORD_S3_*`. See ADR 0084.
4. A fixed **"Recording"** notice is shown to everybody while it runs.

## Design

### Server
- `recording.py` — `Recorder` class: `start(room)`, `stop(room)`, `active(room)`.
  Talks to `livekit.api.LiveKitAPI().egress`. Pure wrapper, easy to fake in tests.
- `recording_config.py` — reads `PTT_RECORD_S3_BUCKET`, `_ENDPOINT`, `_REGION`,
  `_ACCESS_KEY`, `_SECRET`. If any is missing, recording is **disabled** (the
  button is hidden). Secrets only from env; `.env.example` gets the names.
- Files go to `<code>/<time>-<identity>.ogg` (templates `{room_name}`, `{time}`,
  `{publisher_identity}`), so each meeting has its own folder in the bucket.
- Moderator-only message `record_start` / `record_stop` through the existing
  `ClientMsg` Literal (do not forget to add them: see ADR 0083 bug) handled in a
  new `record_relay.py`; the moderator check reuses the one used for `stop_screen`.
- State `recording: bool` is part of the room snapshot, so people who join late
  also see the notice. It is not saved in SQLite (a restart ends recordings that
  were running; egress itself stops when the room closes).
- Participant tracks: with push-to-talk the microphone is published only while a
  person holds the floor. A participant-level egress therefore needs to follow the
  room: start one egress per person when recording starts (everyone present) and
  one when someone joins while recording. This is the main complexity of the
  "one track per person" choice.

### Page
- Moderator: record button in the call bar (icon-only, own tooltip), hidden when
  recording is disabled or the person is not moderator.
- Everyone: a red "Recording" badge near the call clock tab, plus a notice
  ("This call is being recorded") when it starts, and again when someone joins.
- All texts in `lang_en.js` / `lang_es.js`.

### Storage and privacy
- Bucket private; no public URLs. The app does **not** serve the files for now:
  you download them from the bucket console. (A later step could add signed
  download links for moderators.)
- Recordings hold real voices of people: never commit, never put keys in files.
- Retention: set a lifecycle rule in the bucket (e.g. delete after 30 days); the
  app does not delete anything.
- Legal: recording clients usually needs their consent. The badge + notice are the
  minimum; saying it out loud at the start of the call is still the moderator's job.

### Cost (to confirm with the pricing page before building)
- Egress minutes per recorded person, audio-only rate; plus bucket storage
  (a one-hour voice track is a few MB in Opus).
- One track per person multiplies egress minutes by the number of people; a single
  mixed file would be cheaper. Easy to switch later: only `recording.py` changes.

### Transcription (not part of this step)
- The `.ogg` files can be sent later to any speech-to-text service, one file per
  person, which gives who said what. Notes could then go to the shared notes.
  Separate ADR when we get there.

## Steps (RED-GREEN-VALIDATE, ADR 0084 first)
1. ADR 0084 (recording with Egress, consent notice, S3 storage) + consciousness log.
2. Tests with a fake `Recorder`: moderator-only, disabled without config, state in
   snapshot, late joiner gets the flag.
3. `recording_config.py`, `recording.py`, `record_relay.py`, wire in `hub`/`room`.
4. Page: button, badge, notices, i18n.
5. Try it with a real bucket (needs your credentials), then CHANGELOG.

## Open questions for José
- Which bucket provider (R2 has no download fees; S3 is the most common)?
- Is one file per person worth the extra cost, or is one mixed file enough?
- Who besides the moderator may download the files?
