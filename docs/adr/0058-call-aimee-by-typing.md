# 0058 - Call Aimee by typing (Firefox and anywhere without voice recognition)

- Status: accepted
- Date: 2026-12-13

## Context
Calling Aimee by voice (ADR 0057) relies on the browser's speech recognition, which Firefox does not have. The owner chose the
simplest way for moderators there: type the command.

## Decision
- A sparkle button in the button bar, visible only to a moderator in a meeting that has a voice agent (`reserved` in the snapshot),
  opens a small form: a text box with Send and "Stop her". Send sends the same `aimee` message as speaking does, with the typed
  text; "Stop her" sends `aimee_stop`. Escape closes it. No name is needed: typing it is deliberate.
- Everything else is unchanged (ADR 0057): moderators only, one call at a time, 8 s apart, the agent answers once and leaves.
- It is offered in every browser, not only Firefox, so a moderator can type even where voice works.

## Consequences
- Nothing to download and no cost beyond the call itself. The answer is spoken, not shown as text.
- Not done: voice in Firefox (a push-to-talk button with server-side transcription, or a recogniser in WebAssembly, were the
  alternatives considered).
- Checked in a browser: the button shows for the creator, sending shows "Calling Aimee…", and the frames sent are
  `{"type":"aimee","text":...}` and `{"type":"aimee_stop"}`. Not checked: a participant (button hidden), the phone layout.

## Links
- Related: ADR 0057.
