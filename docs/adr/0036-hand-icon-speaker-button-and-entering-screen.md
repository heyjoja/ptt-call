# 0036 — Hand icon, whole "Waiting…", loudspeaker button on phones, and the entering screen

- Status: accepted
- Date: 2026-12-12

## Context
Four requests from the owner: a raised hand should show only its small icon, not the words; on phones the person
should be able to move the sound between the phone's earpiece and the loudspeaker, because on some phones only one of
them works; the word "waiting" must be written whole and disappear when the wait ends; and entering a meeting should
load the radio sound behind `animation/loading.html`, always finishing the animation before the screen is shown.

## Decision
- **Raised hand = icon.** On a participant's tile the state badge for a raised hand (open conversation) and for waiting
  in the floor queue is a small hand drawing; the words stay as its `aria-label` and `title` and in the hidden label
  screen readers read. The other states (speaking, taking the turn) keep their words.
- **"Waiting…" whole.** The talk button says `Waiting…` / `Esperando…` for the three waits (the microphone getting
  ready, the queue, a press still travelling to the server); the longer explanation is the button's `title` and
  `aria-label`. The word is never broken (`white-space: nowrap`) and when the wait is over it disappears and, for a
  person who has learned the button, only the icon remains.
- **Loudspeaker button on phones** (`speaker.js`). Shown only on a phone (the browser says it is mobile and the pointer
  is coarse), in the control bar. It starts on the loudspeaker, as a walkie-talkie is heard aloud, and toggles to the
  earpiece and back; the choice is remembered. Each voice the page plays is sent to the chosen output with
  `setSinkId` when the browser lists a speaker or an earpiece output; Safari, which cannot, gets the system's own route
  menu (`webkitShowPlaybackTargetPicker`); where neither exists the page **says so** and points to the phone's own
  volume and speaker control instead of doing nothing.
- **Entering screen.** When someone enters a meeting (a click on Join or Create, or a refresh that rejoins), a white
  screen shows `animation/loading.html` (served at `/animation/loading.html` from the project's `animation/` folder, so a
  designer can replace the file) and the radio sound is loaded then, not when the page opens. The screen is lifted only
  when the sound is in and the connection is open **and a turn of the animation has ended, and only at the end of a
  turn**, never in the middle. The animation reports its turns through Lottie's `loopComplete`.
- **It can never keep anybody out:** a refused entry lifts the screen at once so the reason can be read; if the file
  does not load in 4 s it is given up; the sound may take 6 s; the whole screen lifts after 15 s whatever happens.
  The animation is skipped (the sound still loads) for people who ask for less motion, in lite mode (the file is 267 KB
  and the lite mode is for slow or metered links) and when the server has it off (`PTT_LOADING_ANIMATION=0`).
- **The offline worker answers only real page loads** with the saved page. It used to answer every navigation, so a
  frame (the animation) received the app itself; frames now go to the network.

## Revision (same day)
"Taking the turn" on a tile is also only a yellow hand now (the talk button already says "Your turn"); its words stay as
the `aria-label` and `title`.

## Consequences
- Every entry takes at least one turn of the animation, 3.6 s plus the time to start it. The shared E2E server has it
  off to keep the suite fast; its own tests run a server with it on.
- **Not verified on a real phone:** the loudspeaker button is tested against replaced `setSinkId` and output lists, so
  it proves the page asks for the right output and tells the truth when it cannot, not that a given phone's sound
  moves. Android Chrome's output names (it may not list an earpiece) and iOS Safari's behaviour are unconfirmed.
- The first idle default is the loudspeaker even on a phone held to the ear until the person taps the button.
- The raised-hand icon is also used for waiting in the floor queue, because the button that asks for the floor is the
  same hand.
- Phone stage layout was tightened (smaller avatar and title, timer above the date) because the longer Spanish title
  was cut off.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Copy `loading.html` into `static/` | The folder `animation/` is where the designer drops new exports; serving it from there keeps one copy |
| Lift the screen as soon as everything is ready | The owner asked that the animation always finishes; cutting it mid-turn looks broken |
| A fixed 3.6 s timer instead of the animation's own events | A different animation would have a different length |
| Force the earpiece or loudspeaker with a hidden call-mode trick | No web API does it; pretending it works is worse than saying so |

## Revision: role stars
The role badge on a tile is no longer a word. The main moderator gets a golden filled star, every other moderator an outlined star in the same white pill as the raised hand. The words stay as `aria-label`/`title` and in the screen-reader label of the tile, in both languages.

## Links
- Related: ADR 0022 (join sound), 0031 (offline worker, lite mode, slow links), 0034 (talk button), 0035 (languages)
