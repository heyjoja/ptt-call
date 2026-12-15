# 0087 - A fact sheet at the start of the notes PDF, and the local folder is forgotten once everything is in S3

- Status: accepted
- Date: 2026-12-14

## Context
José: the notes PDF (ADR 0086) must open with a fact sheet of the call — who was in it, how long it lasted — and then the notes; and once all the files have moved to S3 the meeting's folder in `data/` must be deleted.

## Decision
- **Fact sheet.** `notes.pdf` starts with "Ficha de la llamada": title (if any), code, date and time it started, duration, the people who came (every name the meeting ever saw, with "moderador principal" or "moderador" next to those who had a role) and the agenda (if any); then "Notas" and the notes. The duration runs from the start of the call (the clock the page shows) to the moment the last person left, or to the end if somebody was still there. The people come from the meeting's own database (`Store.people()`), read before it is closed. If nobody wrote notes but people came, the PDF has the sheet and "No se escribieron notas."; if nobody came and nothing was written there is no PDF. The words are in Spanish only for now (the owner's language); a setting would be the way to add English.
- **Forgetting the folder.** `Hub._drop` collects what to keep, closes the meeting's files, and hands the uploads to the archive; when every upload worked (including when there was nothing to upload) the folder `data/<code>/` is deleted (`local_files.forget`, which accepts only a plain folder name and never touches a meeting that was opened again meanwhile). If any upload fails the folder stays, so nothing is lost and the files can be sent again.
- Only when the S3 storage is configured; without it nothing is deleted.

## Consequences
- A meeting that ended or went idle past its limit can no longer be reopened with its link: its chat, board and polls exist only as the files in S3 (the board as an SVG, the notes as a PDF). Before, an idle meeting could come back from disk (ADR 0030).
- The people, polls (counts), chat-side data and the creator's token hash are deleted with the folder. Poll results are not in the S3 files.
- The duration is measured from the meeting's creation, so time spent waiting for the first person counts.
- Checked for real (2026-12-14): two people in a meeting, notes written, the meeting ended; the PDF in the bucket showed the code, the date, "7 s" (the 7 s that really passed), both names with Ana as principal moderator, and the notes; `data/<code>` was gone afterwards; the test files were deleted from the bucket. Tests are written (`tests/test_archive.py`) but were not run. Not checked: a call with several pages of notes, or an upload that fails.
