# 0086 - One folder per meeting in the S3 storage: pictures, whiteboard, notes and the recordings

- Status: accepted
- Date: 2026-12-14

## Context
José: when a call ends, the pictures taken, the whiteboard as an image and the notes as a PDF must go to the S3 storage, in a folder named with the call code; inside it, a `record` folder with the audio. This changes where ADR 0084 put the audio (`record/<code>/`) and needs to turn the whiteboard and the notes, which live in the app's data folder as strokes and HTML, into files.

## Decision
- **Layout in the bucket**, for a meeting with code `<code>`:
  - `<code>/<time>-<n>.jpg` — each picture taken from the spotlight (ADR 0063), as it is.
  - `<code>/whiteboard.svg` — everything drawn, in the box around it, on white, with the page's colours.
  - `<code>/notes.pdf` — the meeting notes.
  - `<code>/record/<time>-<person>.ogg` — the audio, one file per microphone, written by LiveKit while it records (ADR 0084, which is changed by this one: the audio is no longer under a shared `record/` folder and `PTT_RECORD_PREFIX` is gone).
- **When.** When the meeting ends (the main moderator ends it, or it stays empty past the limit): `Hub._drop` hands it to `Archive.keep`, which takes the files from the room and uploads them in the background, because the room is closed right after and the tick must not wait for the network. Nothing is uploaded for a thing that was never made (no picture, an empty board, no notes). A meeting that comes back from disk and ends again uploads again over the same names.
- **Storage settings** are the same five `PTT_RECORD_S3_*` ones; without them nothing is kept in S3 either.
- **No new dependency.** Uploads are a signed S3 request with the standard library (`s3_put.py`); the board is written as SVG (`board_svg.py`) and the notes as a small PDF writer (`pdf_doc.py`, `notes_pdf.py`).

Update (ADR 0087): `notes.pdf` now opens with a fact sheet, and the meeting's local folder is deleted once everything is in S3.

## Consequences
- The board is an **SVG, not a PNG**: a PNG would need a drawing library (Pillow) and José's approval to add it. An SVG opens in any browser and scales; the page's own button still exports a PNG. Texts in the SVG use the page's font name and fall back to the system one, so their width can differ slightly.
- The PDF keeps headings, paragraphs and lists, but not bold, italic or underline inside a line, and only Latin letters (anything else shows as `?`). It is plain on purpose; a nicer PDF would need a library.
- The `record` folder is not created by the app: S3 has no real folders, and only LiveKit writes there when somebody records. A meeting nobody recorded has no `record` folder, empty or otherwise (the listing of the test uploads showed only the three files). José accepted the SVG board, the plain PDF and keeping everything even when nobody records.
- Uploads are lost if the server stops while they run; a failed one is logged and not retried. The files are still in `data/<code>/` on the server, so they can be sent again by hand.
- Meetings are saved to S3 even if nobody recorded audio, as soon as the storage is configured: it holds names in pictures and notes, so the bucket must be private and have a lifecycle rule.
- Checked for real (2026-12-14): a meeting with strokes of every kind, notes and a picture was uploaded to Bunny from this machine, the three objects were listed in the bucket and then deleted; the PDF and the SVG were opened and looked right (accents included). Tests are written (`tests/test_archive.py`) but were not run. Not checked: ending a real call so the hub does it by itself.
