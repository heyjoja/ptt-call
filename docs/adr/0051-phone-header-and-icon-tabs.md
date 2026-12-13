# 0051 - Phone: icon-only tabs and a one-line header

- Status: accepted
- Date: 2026-12-13

## Context
The phone header took three rows (Aura and the share button, the date with the live and link chips, and the tab bar with
words). The owner asked for the tabs to be icons and for the date, "Live" and the link quality to move onto the Aura line
in small print (8 px).

## Decision
- At 760 px and narrower the tabs show only an icon (people, board, raised hand, rules); the words stay in the page, hidden
  but readable by screen readers, so the queue tab keeps its changing name and its count.
- The date, the live chip and the link quality sit beside "Aura" at 8 px; the share button is smaller. The month is
  written short on a phone ("13 dic 2026") because the long one does not fit beside the rest.

## Revision (same day)
The same one-line header applies on the web at 11 px, and everywhere the date is only the day and the short month
("13 Dic", no year), which replaces the short-month-on-phone rule above.

## Consequences
Supersedes the tab and header layout of ADR 0023 on phones. Icons have no tooltip on touch screens: the meaning of the
hand tab (floor queue or raised hands) is learned by use.

## Links
- Related: ADR 0023, 0046.
