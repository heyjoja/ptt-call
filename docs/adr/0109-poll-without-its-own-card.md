# 0109 - The poll without a card of its own

- Status: accepted
- Date: 2026-12-15

## Context
ADR 0108 made the poll a glass card on the main panel. José pointed out that this is a double background: the main panel already is glass, so a second glass card inside it is redundant.

## Decision
- The poll section has **no background, border, blur or shadow of its own**; the main panel's glass is its background. The question, the status pill, the option keys, the counts, the note and the "Cerrar la votación" button stay as ADR 0108 left them (glass keys and white words).
- This replaces the card part of ADR 0108. Desktop only (from 761 px).

## Consequences
- The poll reads as part of the panel, with only its own controls (the option rows) raised above the glass.
- Checked in Chrome at 1500 px with an open poll: no card behind it, all words readable, no page errors. Not checked: the poll with votes, beside a shared screen, the phone, other browsers.
