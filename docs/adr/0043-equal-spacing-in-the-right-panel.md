# 0043 — The blocks of the right panel are spaced and padded alike

- Status: accepted
- Date: 2026-12-13

## Context
In the right panel the queue list sat almost against the moderator tools card (about 5 px) while the card and the rules card were 16 px apart, and the empty-queue box had 18 px of padding against 16 px in the cards. The owner asked for the same margin between all of them so they look alike.

## Decision
- One token, `--stack: 16px`, is the space between the blocks (`.side` gap, a new flex gap in `.tab-queue`, the gap between queue entries) and the padding of the cards and of the empty-queue box.
- The title and its hint inside `.tab-queue` stay together (they are text, not blocks).

## Consequences
- Queue entries are now 16 px apart instead of 12 px.
- A new block in the panel gets the same spacing by being a child of `.side` or `.tab-queue`.

## Links
- Related: ADR 0020 (components)
