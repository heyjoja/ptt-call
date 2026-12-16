# 0116 - The right panel's type is the main panel's type

- Status: accepted
- Date: 2026-12-15

## Context
José: the letters of "Aura" and of the main panel do not match those of the right panel. The main panel's titles are light (300), tightly set, with a soft shadow (ADR 0100); the right panel's titles were semibold 500 with no shadow, and its cards' headings were 15 px semibold.

## Decision
- The right panel's main titles ("Cola de la palabra", the other tab titles) take the main panel's title type: weight 300, 30 px, tracking -0.035 em, line height 1.1, the same soft shadow.
- Its hints take the main panel's label type: 15.5 px, weight 500, tracking -0.01 em, at the same white.
- Its card headings ("Herramientas del moderador") are light, 18 px, tight, with the shadow; the small text in cards and the names in the queue are weight 500 with the same tracking.
- The right panel's tabs are weight 500 with the same tracking.
- Computers only (from 761 px).

## Consequences
- The right panel's text is a little larger and lighter, so its hints wrap onto more lines and a card heading can take two lines.
- Checked in Chrome at 1500 px by reading the computed styles of the main title, the right panel's title, hint and card heading: the same family, weight, tracking and shadow. Not checked: the queue with names, long translated labels, the phone, other browsers.
