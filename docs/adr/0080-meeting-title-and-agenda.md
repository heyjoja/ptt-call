# 0080 - A title and an agenda for the meeting, and a tidier device check

- Status: accepted
- Date: 2026-12-14

## Context
José: a call can have a title that shows in the page title ("Aura | Daily"), and an agenda or topics. Neither is mandatory (asked and answered). In the same request: the microphone and camera tests side by side, the sound bar and the blur option shown only while they are in use, and a blur chosen in the settings used in the call without setting it again.

## Decision
- **Where it is written.** The "create a meeting" form has an optional "About this meeting" block: a title (up to 80 characters) and an agenda, one topic per line (up to 20 topics of 120 characters). The server trims them, drops blank lines and answers 422 to anything too long (`rules.py`).
- **Where it is kept.** Columns `title` and `agenda` (JSON) in the `meeting` table of `chat.sqlite`, added to a meeting saved before them on opening (`store.py`); they come back after a restart. They are set at creation and cannot be changed afterwards.
- **Who sees it.** Every snapshot carries `title` and `agenda`. The page puts the title in the header after "Aura" and in the browser tab (`Aura | Daily`; just `Aura` when there is none, and again once you leave), and the agenda as a numbered list in its own "Agenda" tab of the right panel, which exists only when there is an agenda (`about.js`, `about.css`). On a phone the agenda is shown with the rules.
- **Device check.** The microphone and camera buttons sit side by side. The sound bar shows only while the microphone test runs and the "Blur my background" switch only while the camera test runs; empty message lines are not drawn. The blur choice was already one preference of the browser (`ptt-blur`) used by the lobby test and by the call, so a blur chosen in the lobby is on when the camera is turned on in the call and the call's blur button shows it pressed.

## Consequences
- The title and the agenda cannot be edited during the call; fixing a typo means a new meeting. Letting a moderator edit them is a small next step.
- The agenda is only a list: nothing marks a topic as done or follows it.
- The tab title is the only place outside the header that shows the title; the share link and the invitation text do not.
- Checked in Chrome: the buttons share a row; the bar and the switch appear and disappear with their tests; a blur chosen in the lobby is on in the call (the camera track has the processor); a meeting made with title and agenda shows `Aura | Daily` in the tab, the header and the agenda tab; one made without them shows none of it; and the tab title returns to `Aura` on leaving. The server side was checked by a script (trimming, limits, saving, restoring, a file from before the columns, a request over HTTP); new unit tests were written (`tests/test_about.py`) but not run, because José's saved preference is to run tests only when he asks.
