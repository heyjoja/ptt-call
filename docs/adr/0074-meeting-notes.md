# 0074 - Shared meeting notes in the right panel

- Status: accepted
- Date: 2026-12-14

## Context
José asked for notes of the meeting in the right panel: general to the meeting for now, written in a rich-text field, saved automatically in `chat.sqlite`, shared automatically with everybody and downloadable as a PDF. The panel gets tabs so it is easy to switch between the notes, the queue and what was already there.

## Decision
- **Tabs.** On wide screens the right panel has Queue (the floor queue with the moderator tools), Notes and Rules (`side_tabs.js`, `notes.css`). On a phone a Notes tab joins the existing ones.
- **One document for the meeting.** A single rich-text document, edited by anybody in the meeting. It is a `contenteditable` field with bold, italic, underline, a heading, bulleted and numbered lists and "clear formatting"; pasting inserts plain text; the space bar types instead of pushing to talk (`ptt.js`).
- **Saved and shared as you type.** After 700 ms without typing the page sends the whole document (`notes_set`); the server keeps it, tells everybody else (`notes`) and answers the author (`notes_saved`). Somebody arriving, or coming back, receives the current notes. Last save wins. A change from somebody else waits until you stop typing for a moment and then replaces the text, putting your cursor back where it was.
- **Saved with the meeting.** Table `notes` in `chat.sqlite` (one row, scope `meeting`, with version and last editor), created if missing: meetings saved before this open unchanged, and the notes come back after a restart. Without a data folder they live in memory.
- **Clean on every wall.** The server rebuilds what it is sent keeping only paragraphs, line breaks, bold, italic, underline, two headings and lists, with no attribute at all (so no link, image, style or script survives; a script goes with its content; nesting is capped at 20; at most 100 000 characters) (`notes_html.py`). What a page receives is therefore already clean, and the page cleans it again before showing it or printing it (`notes_html.js`).
- **PDF.** The page builds a clean document in a hidden frame and calls the browser's print, where "Save as PDF" makes the file; the page's title is the proposed name (`notes-<code>-<date>.pdf`). No library is installed and nothing leaves the device.

## Consequences
- **PDF is not a direct download.** The browser's print dialog opens and the person chooses Save as PDF. A one-click download would need a PDF library on the server (such as reportlab); adding a dependency needs the owner's approval, so it was not done. On phones the share sheet or print preview does the same.
- **Last write wins.** Two people typing in the same note at the same moment overwrite each other's last save; waiting for a pause protects the one who is typing, not the other's work. A real co-editing system (CRDT or operational transform) would be a project of its own.
- **Anybody can write and wipe the notes**, moderators or not, and there is no history: only the latest version is kept. If that is a problem, options are moderator-only editing or keeping old versions.
- `document.execCommand` is old and deprecated, but it is the one rich-text command set that works in every browser without a library.
- Checked in Chrome with three people (formatting, sharing within about two seconds, a late joiner, a hostile paste that left no image or script, the database row), the printing frame and its content rendered to a PDF, and an iPhone profile (tab, typing, seen on the desk). Not checked: a real phone's keyboard, a screen reader, or very long notes.
