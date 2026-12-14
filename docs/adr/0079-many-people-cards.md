# 0079 - Many people: the cards scroll sideways and say their name on hover

- Status: accepted
- Date: 2026-12-14

## Context
José: with many people some cards were hidden and the row could not be scrolled sideways to see everyone; and nobody could tell who was connected, because a card's name is cut short ("Beat…").

## Decision
- **The row of cards scrolls sideways** when there are more than fit (`call.css`, wide screens, three or more people): the row is limited to the width of the panel, each card keeps its size (`flex: 0 0 112px`) instead of shrinking, and the row scrolls with a thin scroll bar, a touchpad or touch. A mouse wheel over the row also scrolls it sideways (`roster.js`), which a wheel does not do by itself. Padding inside the row keeps the glow of a speaking card from being cut at its edges.
- **A tooltip with the name.** Hovering a card shows the person's full name; your own says "Ana (you)". It is the tooltip of ADR 0064, set as the card's `title`.
- With exactly two people (the spotlight) there are at most three cards, so nothing changes there.

## Consequences
- The cards out of view are still not seen at a glance: with twenty people one has to scroll to find somebody. A count ("12 people") or a list in the right panel would help and was not done.
- Tooltips do not exist on touch screens (ADR 0064), so on a phone a name that is cut short stays cut short; on a phone the cards are a grid and show every card.
- Checked in Chrome with ten people: the row scrolls, the last card ends inside the panel, the wheel scrolls it, and the tooltip shows the name. Not checked: twenty or more, a touchpad, or a Windows scroll bar.
