# 0085 - The talk button in the exact middle of the button bar, and the header buttons in order

- Status: accepted
- Date: 2026-12-14

## Context
José: the microphone must be in the middle of the main buttons. The bar was one row with the talk button near its end, so its place depended on which other buttons a person had. Two earlier header problems came with the record button of ADR 0084: the new button was lost in the middle of the header (four children under `space-between`), and with the right panel closed the button that opens it sat below the clock tab instead of beside the link button.

## Decision
- The bar has two halves of equal width with the talk button between them (`.ctl-side`, `flex: 1 1 0`), so the talk button is exactly at the centre of the panel whatever each half holds. Left: camera, background blur, share screen, snapshot, whiteboard. Right: raise hand, speaker, poll, Aimee. A half that has no room wraps its buttons.
- On a phone (up to 760 px) the halves vanish (`display: contents`) and the bar is as before: the buttons in a row and the talk button under them, full width.
- Header: the record button sits at the right end beside the link button; with the right panel closed the button that opens it sits in the same row, just left of the clock tab, and the header leaves room for it.

## Consequences
- Checked in Chrome as a moderator at 1400, 900, 1700 and 390 px wide: the talk button's centre equals the panel's centre in every size, and the phone looks as before. At 900 px a half with few buttons next to a wide talk button wraps into two rows.
- E2E tests that assumed button positions in the bar were not run or adapted.
