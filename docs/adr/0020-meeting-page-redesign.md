# 0020 - Meeting page redesign after the reference design

**Status:** accepted
**Date:** 2026-12-12
**Spec:** `idea1.png` (the owner's reference), plan.md (Part 1 client)
**Deciders:** José Martínez

## Context
The demo page was an unstyled column of buttons. The owner supplied a reference design for a video
meeting (`idea1.png`): three soft panels, a large stage, a row of participant tiles with name pills, a
control bar with a red leave button, and a list panel on the right, in Poppins with a blue accent.

## Decision
Follow the reference's look and layout, translated to what this product has (no video, no chat):
- **Left rail:** the logo on top and the person's own avatar at the bottom.
- **Header:** title, today's date, a "Live" chip (amber "Reconnecting..." while it retries) and a
  **Share meeting link** button that copies the address (it falls back to a prompt when the clipboard is blocked).
- **Stage** (the reference's video): who has the floor, as a large avatar with initials, a title ("ana is
  speaking", "You have the floor", "The floor is free", "Waiting for X to take the turn"), the countdown, and a
  pulsing ring while someone talks. Before joining, the stage holds the join form (the **lobby**); a refusal
  such as an invalid name brings the lobby back with the reason shown.
- **Participants** as tiles: a color and initials per name, the name in a pill, role and state badges, and the
  moderator's buttons under the tile.
- **Controls:** request the floor, the talk button (blue; amber "Wait...", green "Speak now", ADR 0019) and, for
  the main moderator only, a red End meeting.
- **Right panel:** the floor queue as cards, the moderator tools (take the floor away, limits) and the call info.
- **Responsive:** below 1180 px the panels stack; at phone width the tiles are two per row.
- **Type:** Poppins (400/500/600/700, Latin subset, OFL) is vendored in `static/vendor/fonts`, so the page
  asks no font service for anything. Styles live in `style.css` (base, layout) and `components.css`.
- **Contracts kept.** The element ids and the first child of each list item (a plain text label such as
  "you (main moderator) (speaking)", visually hidden) are unchanged, so every earlier E2E flow still runs;
  the pictures and badges are extra elements after it. Avatar colors are a stable hash of the name.

## Revision: "Create a meeting" starts the meeting (same day)
The first version only filled a code into the join form and moved the cursor to the name field, under a quiet
secondary button. Nothing said "meeting created" and the visitor was still facing "Join a meeting", so it looked
broken; the tunnel log showed a person creating a meeting and never entering it. Now the lobby asks for the
**name first**, and **Create a meeting is the primary action**: it creates the meeting, stores the creator
token and joins at once as the main moderator, with the link already in the address bar. Without a name it says
so and creates nothing; if the server fails it says "Could not create the meeting". Joining with a code is the
secondary action below it.

## Consequences
- Verified by 6 new E2E flows (lobby and meeting views, a refusal returning to the lobby, the share button,
  tiles, stage titles, no sideways scrolling on desktop and phone sizes), the 46 earlier flows, and screenshots
  of the lobby, a desktop meeting, the talk states and a phone, compared against the reference.
- **Left out on purpose:** a Leave button (closing the tab still leaves the person listed until the grace
  period ends, ADR 0017), the reference's chat panel and video, and its decorative navigation icons.
- **Not done or not checked:** a dark theme; a formal contrast or screen-reader audit (labels are provided);
  browsers other than Chrome; a real phone; names in right-to-left scripts. Avatars use initials, not photos.
- The "Wait... / Speak now" label and the existing messages keep their exact text, since tests and ADR 0019 rely on it.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| A CSS framework (Tailwind, Bootstrap) | Fast | A build step or a CDN, and still custom work to match the design | Hand-written CSS is small here (about 150 lines) |
| A font service (Google Fonts) | No files | A third-party request on every visit | Vendored, like the LiveKit client |
| Rewrite the tests around the new markup | Free structure | Throws away the safety net during a visual change | Keep the contracts, add new tests |
| Add video tiles | Closer to the picture | Out of scope (audio-only product) | Not asked, big cost |

## Revision: popup for a missing meeting
Joining with a code that does not exist (close code 4404) opens a modal `<dialog>` naming the code, with an OK button that returns focus to the code field. The status line still says "meeting not found". Other refusals are unchanged.

## Links
- Supersedes: N/A
- Related: 0004, 0013, 0017, 0019
