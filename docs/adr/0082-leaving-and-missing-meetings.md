# 0082 - Leaving a meeting leaves nothing behind, and a missing meeting is forgotten

- Status: accepted
- Date: 2026-12-14

## Context
José: (1) the tabs of the right panel (Queue, Notes, Rules) should take all the width the panel leaves its content, so the bar is not narrower than what is under it; (2) a poll open when one leaves the call stayed on the page; (3) a meeting that no longer exists stayed in the address and the page seemed to keep trying to connect; the address should be clean after pressing OK on the "meeting not found" notice, so the notice does not come back.

## Decision
- **Tabs.** The bar spans the content width of the panel (no right margin); it sits below the panel's own show/hide button instead of beside it, and the tabs have more room.
- **Leaving.** When the page goes back to the join form it also clears the poll (its page, its state and `data-poll`), the notes (the editor, so they cannot show in the next meeting), the title and the agenda (and its tab), the whiteboard mode (the people go back to the centre) and the phone tab, besides what was already cleared (Aimee's and the poll's pop-ups, the call-time and the address) (`ui.js`, `poll.js`, `notes.js`, `about.js`).
- **Coming in.** A refused connection no longer passes for a meeting: the address and the meeting view change only when the server sends its first message (`joined` or `resumed`), not when the socket opens. A meeting that does not exist closes the socket right after it opens, so before this the page showed the dead meeting in the address, and for an instant in its view, before sending the person back.
- **The notice.** On OK the address goes back to `/` (keeping `?lite=1`, `?lang=…`), the saved place in that meeting (`sessionStorage`) is forgotten and the code field is emptied, so a reload does not try to join it again and the notice cannot return. Until OK the address of an opened link stays as it was.

## Consequences
- A person who comes back to a meeting that ended while they were offline sees the notice once, and the page is clean after OK.
- The join form can stay in "create" mode after leaving a meeting created from it, with its title and agenda still typed; that was not changed.
- Checked in Chrome: a poll open when the meeting ends leaves no trace and the next meeting has no old notes; a person offline when the meeting ended never sees the dead address, gets the notice once, and after OK and a reload sees nothing. Not checked: a phone, or a server restart in the middle.
