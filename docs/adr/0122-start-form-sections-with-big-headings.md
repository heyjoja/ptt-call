# 0122 - Each thing the start form asks is its own block, with a bigger heading

- Status: accepted
- Date: 2026-12-15

## Context
José, pointing again at Construct Design's "Lull" (one question per screen under a heavy title): the form for creating a meeting is one long column, and it should be more comfortable, with a bigger label on each section so it is clear that each thing asked for is a separate part.

## Decision
- **Section headings are bigger:** "Tu nombre", "Código de la reunión", "Revisa tus dispositivos", "Sobre esta reunión (opcional)" and "Reglas de esta reunión" are 22 px, bold, tightly set (-0.02 em), white with a soft shadow, instead of 13-14 px. The labels of the single fields inside a section ("Título", "Agenda", "Cada turno dura hasta") stay small, so the two levels read apart.
- **More air between sections than inside them:** 34 px between sections (16 px before), 14 px between a heading and its fields.
- Lull's actual pattern, one question per screen with a progress bar, was **not** built: the form stays one scrolling column (ADR 0118) with clearer blocks. A step-by-step version is possible later if the column still feels long.
- Computers only (from 761 px), in `lobby_lull.css`.

## Consequences
- The form is taller; on a short window it scrolls a little more, under the fixed title.
- Checked in Chrome at 1500 by 1100 px: the join form and the create form, with the headings sized as above and the join block hidden while creating. Not checked: English headings (they may wrap), the phone, other browsers.
