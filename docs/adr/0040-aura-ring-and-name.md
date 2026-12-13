# 0040 — The Aura ring for whoever speaks and for the talk button, and the page is named Aura

- Status: accepted
- Date: 2026-12-12

## Context
The project will be renamed Aura. The owner's reference (`idea2.png`) shows a clean white ring with a soft rainbow glow around it. Until now a speaking person had a coloured ring of their own hue (avatar) or a green outline (tile), and the talk button had a blue or green halo.

## Decision
- Two shared tokens in `style.css`: `--ring` (a 3 px white ring) and `--aura` / `--aura-soft` (four soft glows: red, yellow, cyan, violet). They are plain `box-shadow`s, so they follow any shape (round avatar, tile, pill button) and cost nothing more than the old shadows; the pulse only swaps between the strong and the soft glow, and lite mode still turns animations off.
- Used by the speaking avatar (`.speaking-now`), the speaking tile, the talk button while transmitting (`#ptt.talking`) and while it blinks with the microphone off (`#ptt.blink`).
- The page title and the heading of the meeting are "Aura" in both languages (`top.title`, `<title>`, the rail's label). The rest of the project (package, repo, docs) keeps the name ptt-call until the rename is done as its own change.

## Revision: glow only
The speaking tile and the talk button no longer have the white ring; the glow alone is enough. The speaking avatar keeps its white ring.

## Revision: a tighter glow
The glow reached about 36 px and ran into neighbouring elements; its offsets and blur are now about a third as large (`--aura`: 4-5 px offsets, 12 px blur; `--aura-soft`: 2-3 px, 8 px).

## Revision: the glow answers the press at once
The talk button's glow used to wait for the floor to be granted (and the microphone to be ready), so a press that ended in "Waiting…" showed nothing for a moment. Now a press shows the glow immediately (`#ptt.aura`, set from `state.pressed`, with a redraw in the press handler), whatever the button's words say; green still means the microphone is live.

## Consequences
- The scrolling part has 26 px of side padding with the same negative margin (`.main-scroll`), so the glow of a tile in the first or last column is not cut by the scroll box (it was, as first seen in the owner's `problema2.png`); the content stays where it was. Very narrow windows still clip the glow at the panel's own edge.
- The talk button stays blue or green; only its halo changed.
