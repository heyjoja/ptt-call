# 0063 - Snapshots of the spotlight, kept in the meeting folder

- Status: accepted
- Date: 2026-12-13

## Context
José: next to the talk button, a snapshot button takes a picture of what the spotlight shows and saves it in the call's folder. The call's folder is `data/<code>/` (ADR 0030, 0044).

## Decision
- A camera-shaped button beside the talk button, shown only while somebody is in the spotlight (ADR 0062). The page draws a 1280x720 frame on a canvas: the other person's camera if it is on, otherwise their card (initial on their colour), and sends it as a JPEG (base64) in a `snapshot` WebSocket message. Going through the WebSocket means only a member of the meeting can send one.
- The server (`snapshots.py`) checks it: valid base64, starts as a JPEG, at most 1.5 MB, one per person every 2 s, 200 files per meeting, and only when meetings are saved (`PTT_DATA_DIR` not empty). It writes `data/<code>/snapshots/<date>-<time>-<n>.jpg`, a name that never contains a person's name, and answers `snapshot`: when it was saved, to everybody, with the file name, who took it (`user`) and whose picture it is (`of`, the person in the spotlight, only if a member); when refused, only to the sender with `name: null`. Everybody sees a message over the call for five seconds: "Ana took a snapshot of Bob", "Ana took a snapshot of you", "You took a snapshot of Bob".
- Nothing else reads the folder: the page has no way to list or download the pictures yet.

## Consequences
- The folder now holds pictures of people as well as names: it is personal data. Never commit or share it (AGENTS.md), and deleting the meeting's folder forgets them.
- Anybody with the link can fill 200 files of up to 1.5 MB (300 MB) in one meeting; the cap and the rate limit make it bounded, not impossible.
- The person photographed and everybody else are told at the moment it happens (this answers the consent worry of the first version), but they cannot refuse it, and a person who is away from the screen can miss the five-second message.
