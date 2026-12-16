# 0123 - The space bar is a space in every field that takes words

- Status: accepted
- Date: 2026-12-15

## Context
José: typing the agenda, he could not type a space inside a line, and a topic is often more than one word. The space bar is the push-to-talk shortcut (ADR 0002 and later), and the page-wide key handler ignored the key only for single-line inputs and editable areas, not for the agenda's multi-line field (`<textarea>`): it cancelled the keystroke, so no space was written.

## Decision
- The push-to-talk shortcut ignores the space bar in any `INPUT`, `TEXTAREA` or `SELECT` and in editable areas (`ptt.js`), so a field that takes words receives its spaces.
- A browser test types two agenda lines of several words and checks the text (`tests/e2e/test_agenda_space.py`); it was not run through pytest (the owner runs the suites on request).

## Consequences
- The cause is read from the code; the old behaviour was not reproduced before the fix. After it, in the running page, a two-line agenda with spaces and a title with spaces were typed and read back unchanged.
- Any future text field is safe by its tag. A custom field made of a plain element would need to be editable (`contenteditable`) or added to the list.
