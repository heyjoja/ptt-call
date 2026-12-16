# 0108 - Polls in the glass style of the main panel

- Status: accepted
- Date: 2026-12-15

## Context
José's `error9.png` shows the poll on the main panel as a white card with pale option rows. Since the main panel became glass (ADR 0099) the option labels inherited its white text and disappeared on the pale rows, and the white card broke the look of the sidebars and the panel. He asked for the poll to match the design.

## Decision
- The poll is a **glass card** like the main panel's cards (the same fill, blur, glow and hairline as the sidebar cards), not a white card.
- Each option is a **glass key** with white words and a soft rim; the chosen option (`mine`) has a white ring. The bars are a light gradient over a dark track, the counts soft white, the "Abierta" status a small glass pill.
- The "Cerrar la votación" button is a white-outlined glass button with white words.
- The poll's **creation dialog** (`#poll-dialog`) is not changed in this step: it is a separate pop-up over the page with its own white form, and was not part of the complaint. It can be restyled the same way if wanted.
- Desktop only (from 761 px), as the rest of the glass; the phone keeps its own poll tab.

## Consequences
- Option labels are readable on the glass; the 0% bars are dark, which is the glass track, and they fill in the accent as votes come in.
- Checked in Chrome at 1500 px with an open poll of three options: the card, the rows, the counts and the button, no page errors. Not checked: a poll with votes (the fill colour), a poll with a shared screen beside it, the creation dialog, the phone, other browsers.
