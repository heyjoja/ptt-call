# 0120 - Smaller, light placeholders in the start form

- Status: accepted
- Date: 2026-12-15

## Context
José asked for the placeholders of the start form's fields (for example "p. ej. Juan Pérez") to be smaller and light.

## Decision
- In the start form (computers, from 761 px) the placeholder text is 13 px, weight 300 (Poppins light, the file added in ADR 0100), letter spacing -0.005 em, at 60% white. The typed text stays 16 px, weight 500.

## Consequences
- The placeholders read as hints, clearly different from typed text.
- Checked in Chrome at 1500 px by reading the computed style of the name placeholder. Not checked: the phone, other browsers, or a placeholder on a light part of the paint.
