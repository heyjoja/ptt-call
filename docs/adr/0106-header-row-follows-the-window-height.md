# 0106 - The header row follows the window's height

- Status: accepted
- Date: 2026-12-15

## Context
ADR 0105 aligned the header's buttons and the clock by measuring at one window size (1500 by 820 px). José's `error7.png`, from a larger window, showed the record and link buttons lower than the open-panel button and the clock. The cause: the record and link buttons sit in the page's flow, at a height that follows the window (3% of its height, between 12 and 30 px, plus a constant), while the open-panel button and the clock had fixed offsets copied from the one window measured.

## Decision
- The open-panel button and the clock use the same expression as the flow: `clamp(12px, 3vh, 30px)` for the button's top, and that minus 12.6 px for the clock tab's top, so the pill's centre equals the buttons' centre.
- Measured at five window sizes (1500 by 820, 1920 by 1080, 1440 by 900, 1280 by 720, 1700 by 1200) with the right panel closed: the record, link and open-panel buttons and the clock pill share the same centre (64, 67, 69, 72 and 72 px), to the pixel.

## Consequences
- The lesson, for ADR 0105: aligning by one measured number works only for the size measured; the layout's own expression has to be reused.
- A zoomed page or a window with an unusual height is covered by the same expression but was not measured; the panel-open state was measured only at 1500 by 820 px.
- Not checked: the spotlight header's chips beside the buttons, a phone, or other browsers.
