# 0102 - No backing behind the words of the main panel

- Status: accepted
- Date: 2026-12-15

## Context
Since ADR 0095 and 0099 the words on the main panel sat on dark or light glass chips: the "Aura" title block, "La palabra está libre", its hint, and "Hablando: nadie" with the turn timer. José's `error3.png` shows the boxes behind the text, and he says they should not exist.

## Decision
- The title "Aura" and its date and status line, the stage title "La palabra está libre", its hint and the "Hablando: nadie" line carry **no background, border, blur or shadow of their own**. They sit straight on the glass of the main panel and the paint, in white (the hint and the speaker line a little softer), with a soft text shadow for contrast.
- The timer chip next to the stage stays a glass pill only where it was not in error3 (the clock in the corner keeps its glass pill, which is a control-like surface, not a sentence).
- Computers only (from 761 px), with the whiteboard off, as the rest of the glass.

## Consequences
- The words are lighter in weight on the paint and rely on the shadow to read on the near-white parts; the text shadow is stronger for the stage title than before.
- Checked in Chrome at 1500 px with the classic view: the title, the stage words and the speaker line have no boxes, and the page had no errors. Not checked: the spotlight header, a long meeting title, the whiteboard view, a clicked person's card, other browsers, or the near-white parts of the paint behind the stage words on a very bright screen.
