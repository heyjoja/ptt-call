# 0081 - Drag the row of cards with the mouse

- Status: accepted
- Date: 2026-12-14

## Context
José: the row of people's cards should be dragged sideways with the mouse, as on a phone you swipe it: an open hand over the cards, a closed hand while pressing and dragging. A phone already scrolls it with a swipe.

## Decision
- When the row has more cards than fit, hovering it shows an open hand and pressing and dragging closes the hand and scrolls it (`drag_scroll.js`, `call.css`). The main button and the secondary (right) button both drag; no context menu opens over the row.
- A press that does not move more than 4 px is still a click on the card, and the click that ends a drag is swallowed so a drag never presses a card.
- Only a mouse is handled: touch and pen keep the browser's own swipe, and the mouse wheel keeps scrolling the row sideways (ADR 0079).
- The open hand appears only while there is something to scroll to.

## Consequences
- The row is also a place where text cannot be selected while dragging.
- The secondary button now has no menu on the row (nothing on a card had one).
- Checked in Chrome with ten people: the open hand on hover, the closed hand while dragging, drags left and right with either button, a plain click still reaching the card and a drag not. Not checked: a real touch screen (the handler ignores touch), a touchpad, or Windows.
