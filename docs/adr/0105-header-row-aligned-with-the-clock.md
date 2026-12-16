# 0105 - The header row aligned: the buttons and the clock on one line

- Status: accepted
- Date: 2026-12-15

## Context
José's `error6.png` shows the header out of line: the clock pill sat higher than the buttons, and with the right panel closed the button that opens it was a few pixels higher than the record and link buttons. He asked for the clock to come down and for the record, share and open-panel buttons to line up with each other and with the clock.

## Decision
- **One centre line** for the header: the record, the link and the open-panel buttons (44 px each) and the clock pill share the same centre, 67 px from the top of the page (measured). The clock tab moves down 12 px inside the panel so its pill is centred on that line.
- **The open-panel button has one definition**: its top and right are set once, in `glass_panels.css`; a second, conflicting rule in `call.css` (28 px, 192 px) that made it sit higher was removed.
- The buttons keep 8 px between them and 12 px to the clock.

## Consequences
- The clock tab is shorter in its corner; its top 12 px are now above the page's own tab edge. Checked visually; the corner notch is gone since ADR 0099, so nothing is cut.
- Checked in Chrome at 1500 px by measuring: centres at 67 px for every element, with the panel open and closed, and a capture of the closed state. Not checked: other widths, the spotlight header's chips beside them, or a phone.
