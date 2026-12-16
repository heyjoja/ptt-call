# 0098 - The side panels as frosted glass, after "Alarm cards"

- Status: accepted
- Date: 2026-12-15

## Context
With the wet paint as the background of the whole page (ADR 0097) the side panels, still a fixed navy-to-blue gradient (ADR 0096), sat on it like opaque blocks. José asked for them in the style of Construct Design's "Alarm cards": frosted glass cards over a picture, each with a hairline rim, round glass keys, white words, and the accent on what is chosen. The component is React and draws its frost from a blurred copy of its picture; here the "picture" is a WebGL canvas, so the browser's backdrop blur is used instead.

## Decision
- **The left rail and the right panel are glass slabs** (36 px corners): a white-to-clear diagonal fill over a navy cast, a blur with brightness and saturation (`backdrop-filter`), an inner glow, and a **hairline rim** that is bright at the top left and almost gone opposite (a masked gradient, as in the component). The cast and the lower brightness than the component's are on purpose: the paint here runs to near white and the words are white.
- **What sits in the right panel is glass too:** the queue cards, the moderator tools, the rules, the agenda, the person card and the notes editor are lighter glass cards (28 px corners, the same glow and rim, no blur of their own), with white words (62-70% white for the small print).
- **Round keys:** the panel's toggle, the notes' formatting tools, the buttons on cards and the rail's language button are the component's translucent round keys, squeezing on press. The tabs are a glass pill and the chosen tab takes the accent (the app's blue, where the component's is red-orange). The "take the floor away" button keeps a red tint; the logo stays on its white disc; the end-meeting button stays red.
- Motion is the component's: its spring and 160-420 ms transitions, cut to 1 ms under reduced motion. The component's sliding row, swipe, sound, picture drift and autoplay were not brought: they belong to its alarm list.
- Computers only (from 761 px). This replaces ADR 0096's gradient panels.

## Consequences
- Three backdrop blurs (the two slabs and, through them, the button bar and chips) over a moving canvas cost GPU time; nothing was measured.
- The glass is bluish grey over the light parts of the paint and clear blue over the dark ones, so the panels do not look identical at every moment.
- Checked in Chrome (software WebGL) at 1500 px with three people: the queue with two cards and the moderator tools, the notes tab, the rules tab and the left rail; no page errors. Not checked: the agenda tab, a clicked person's card, typing in the notes (the editor's text is now white), a poll, the whiteboard view, other browsers (backdrop blur), a screen reader, or the E2E tests.
