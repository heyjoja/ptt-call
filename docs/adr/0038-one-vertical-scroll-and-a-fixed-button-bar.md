# 0038 — One vertical scroll in the centre, nothing scrolls inside it, and a button bar that stays put

- Status: accepted
- Date: 2026-12-12

## Context
ADR 0029 made the page fit the window by letting inner panels scroll: the stage and the participant list could each
scroll by themselves inside the centre, which itself scrolled, and the talk bar was `sticky` inside that scroller. With
many participants the owner found nested scrolling, content hidden under other content (a role badge over an avatar,
the stage timer over the date, tiles cut by the list's own scroll box) and a bar that depended on the scroller. The
request: the centre scrolls vertically and never sideways, nothing inside it scrolls on its own, nothing hides under
anything else, and the main button bar is fixed so it works on a phone and on a computer however long the scroll.

## Decision
- **One scroller:** `.main-scroll` holds the header, tabs, status, stage and participants and is the only thing in the
  centre that scrolls: `overflow-y: auto`, `overflow-x: hidden`. The stage and the participant list lost their own
  scroll boxes and their shrinking: they take the height they need and the centre scrolls to reach them.
- **The button bar is outside the scroller.** On a computer and a tablet it is the last row of the centre panel: it never
  moves, and since the scroller ends where it begins, nothing can slide under it. On a phone it is `position: fixed`
  to the bottom of the screen (as before) and the page above it ends where it starts.
- **Nothing hides under anything:** a participant card is a grid with one cell for each part (roles, picture, name, signal
  strength) instead of parts floated over the picture; the stage's "Speaking" label and timer sit in a row under the
  text instead of floating in its corners; a long role may use two lines but is never wider than its card, because the
  scroller cuts anything that sticks out sideways.
- **Sideways:** both the centre scroller and the right panel have `overflow-x: hidden`, and tests check that nothing is
  wider than they are in English and Spanish, down to a 360 px phone.
- The page itself still never scrolls (ADR 0029): only these two panels do, and only downwards.

## Consequences
- At very high zoom the whole centre (header included) scrolls, because the fixed bar and a header would leave no room
  for content; the bar is always reachable.
- "Fixed" on a computer means "outside what scrolls" (a flex row), not `position: fixed` against the window, so it is
  always exactly under the centre column at any width without hard-coded offsets.
- The right panel (queue, rules, moderator tools) is a second vertical scroller, by design, as a separate panel.
- Cards are a little taller than before because nothing is drawn over the picture any more.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Keep the bar `sticky` inside the scroller | It lives inside the thing that moves; content is hidden behind it |
| `position: fixed` on a computer too | It needs the centre column's left edge and width hard-coded, which change at every breakpoint |
| Keep inner scroll boxes and just hide their bars | Nested scrolling traps the wheel and the finger |

## Links
- Supersedes (in part): ADR 0029 (inner panels scrolling, sticky bar); related: ADR 0023 (phone bar), 0035 (long Spanish words)
