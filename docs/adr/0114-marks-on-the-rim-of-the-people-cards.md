# 0114 - The marks on the people's cards: round glass chips on the rim of the circle

- Status: accepted
- Date: 2026-12-15

## Context
José's `error12.png` shows the small icons of a person's card (the role star, the connection bars, the agent's status dot) as white rounded rectangles floating at the corners of the card, off the circle and unlike the glass design. He asked to adjust their look and position and to look in the Construct Design library for something that could serve.

## Decision
- **From the library:** a search of Construct Design for avatar badges and status marks found the "Contact pill" (a small dark glass pill with a round portrait and a **live dot**). What was taken from it is the way the dot is pinned: small, solid, on the portrait's rim, with a ring in the surface colour around it, and a soft ping while it is live. Its code was read from a temporary file and nothing was installed; the library has no ready-made badge for this.
- **Position:** the marks sit on the circle's edge at its four diagonals, centred on the rim of the 96 px circle: **NE** the role (a gold star for the main moderator, a white outline for a moderator); **NW** the raised hand (gold); **SW** the connection (three bars, still green, amber or red); **SE** the voice agent's dot (amber on standby, green with a ping while she is in the call, with a dark ring round it).
- **Look:** each mark is a 22 px round glass chip (translucent white, blur, a light inner rim and a soft shadow, icons at 12 px), the same material as the buttons and panels. While somebody speaks, the word "hablando" is a small green glass pill centred above the ring.
- Only for the cards outside the right panel (the people in aside mode keep the small circles of ADR 0107). Computers and phone share the card.

## Consequences
- The marks no longer cover the face or float apart from it; they read as part of the ring.
- A card can show up to four marks, one per position, so two marks never fight for a place.
- Checked in Chrome with three people (a main moderator speaking, one with a raised hand, the agent on standby): all four positions were seen, the bars were fixed after a first try drew them as a line (a grid rule beat the flex one). Not checked: the live (green, pinging) agent dot, a moderator who is not the main one, the spotlight thumbnail, reduced motion, other browsers.
