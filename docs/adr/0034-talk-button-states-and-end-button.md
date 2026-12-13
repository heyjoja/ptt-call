# 0034 — Talk button that teaches itself away, microphone state, blink when talking muted, End button in the side bar

- Status: accepted
- Date: 2026-12-12

## Context
Four requests from the owner about the main button and about leaving by mistake: once a person has pressed the talk
button the words on it should go, leaving only the microphone icon; an off microphone should show a "microphone off"
icon on the blue button and an on microphone a live icon on a green one; a person who talks with the microphone off
should see the button blink; and the red End meeting button should move to the left side bar because next to the talk
button it invites mistakes.

## Decision
- **Words that go away.** After the first press of the talk button (any press, hold or tap) the page remembers it in
  this browser (`localStorage` `ptt-learned`) and the **instructions** on the button ("Hold to talk (or hold Space)",
  "Talk", "Talking: tap to mute") are hidden visually. The words stay in the page (`textContent`, `title`, `aria-label`)
  for screen readers and for a mouse hover. Words that report **what is happening** keep showing ("Your turn: hold to
  talk", "Wait…", "Speak now", "Waiting for the queue", "Waiting for the server…", "Microphone problem…"): they are
  news, not instructions, and the person needs them.
- **Icons and colour.** Not transmitting: a crossed microphone on the blue button. Transmitting: a live microphone on
  the green one. Getting ready: amber, crossed. This is the same in push-to-talk (green while the button is held and the
  microphone is live) and in the open conversation (tap to switch).
- **Blink when talking muted.** The page listens on this device, only to answer yes or no, and when it hears the person
  talk while their microphone is off the button pulses with a red outline (a still red outline where animations are
  off: lite mode, reduced motion). Voice is "at least 3 loud moments in 1.5 s, above 0.015 and 3x the room's
  background", so speech counts and a knock on the desk does not. In the open conversation it applies whenever the
  microphone is off; in push-to-talk whenever the person is not holding the button, **except while somebody else has
  the floor**, because then their voice is coming out of our speakers.
- **Listening is opt-in by behaviour.** It starts only for someone who has already pressed the button and whose browser
  already has the microphone permission (or has just published successfully), while a meeting is open and the page is
  visible. It never asks for permission, never records or sends anything, and stops when the page is hidden. A
  `localStorage` key `ptt-voice-hint=0` turns it off.
- **End meeting moves to the left bar** as a red power icon (a top-bar button on narrow screens), labelled "End meeting
  for everyone", still asking for confirmation. It is no longer beside the talk button, and on a phone it is at the top,
  far from the thumb that holds the talk bar.
- The "Speaking: …" label is hidden on phones: the stage title says the same and the label covered it on a short stage.

## A bug found by the full suite, and what prevents it now
The first version hid the words at the moment of the first press. The button then shrank from 300 px to 120 px under
the pointer, the browser fired `pointerleave`, and the page took it as letting go: the speaker lost the floor a second
after the first press (8 E2E tests failed). Three changes keep the press safe: the words go **when the person lets
go**, not while the button is under their finger; the page **captures the pointer** while the button is held, so a
finger that drifts or a button that changes size no longer counts as releasing; and a person who has learned keeps one
width (120 px) in every state, so only the states with words get wider. A test presses near the button's edge with the
mouse and holds for 2.5 s; it fails with the old behaviour and passes now.

## Revision (same day, after use)
The End meeting button is drawn as an exit icon (an arrow leaving a door), not the power symbol, which read as "turn
the app off". It is hidden whenever the person is not in a meeting (the lobby, a lost connection, a meeting that ended)
and is shown again by the next snapshot that makes them the main moderator; before this it stayed on screen after the
meeting ended until the page was reloaded.

## Revision (ADR 0037)
The hint for talking with the microphone off no longer draws a red outline: the microphone drawing blinks with a soft
halo in the button's own blue. It is still only for the person who is muted.

## Consequences
- **Privacy and battery:** while a returning person has a meeting open and visible, the browser shows its "microphone in
  use" sign and the device keeps a capture stream open, even when they only listen. Nothing leaves the device, but it is
  visible and not free; there is no setting in the page yet, only the `ptt-voice-hint=0` key.
- **False alarms:** in the open conversation other people's voices from the speakers can still be picked up (echo
  cancellation helps, headphones solve it). In push-to-talk the floor rule avoids most of it.
- **Verified:** with Chrome's fake microphone (a beep twice a second) the button blinks only with the microphone off,
  stops when it is on, does not blink while another person holds the floor, and nothing listens without the permission or
  before the first press. **Not verified:** real speech, noisy rooms, phones, battery, Firefox and Safari (where the
  permission cannot be queried, so listening starts only after a successful publish in that visit).
- Pointer capture changes push-to-talk slightly: sliding the finger or the mouse off the button while holding no longer
  ends the turn; only letting go does.
- A new person never sees the words disappear until they press once; a person on a shared computer who never cleared
  the browser keeps the icon-only button.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Hide every word on the button | The person would miss "Your turn" and "Microphone problem", which are not instructions |
| Detect speech on the server | Audio is not sent while the microphone is off, and it should not be |
| Ask for the microphone when joining to power the hint | A prompt for people who only listen; the permission is already there after the first press |
| Keep End meeting on the talk bar with a bigger confirmation | The bar is where the thumb lives; distance is a better guard than another dialog |

## Links
- Related: ADR 0019 (talk cue), 0023 (phone layout), 0028 (open microphones), 0010 and 0014 (End meeting), 0030 (data)
