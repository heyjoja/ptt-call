# 0117 - The start form in the style of "Lull"

- Status: accepted
- Date: 2026-12-15

## Context
José asked for the start form (create or join a meeting) to look more like Construct Design's "Lull" onboarding: an iPhone flow of full-bleed blurred light grounds, heavy white display titles, frosted pill fields and a dark pill button with an arrow. The design is a React phone screen with ten screens, a wheel and a keyboard; only its look is used here, not its flow, since the form is one screen.

## Decision
- **Title:** heavy white display type, 40 px, line height 0.98, tracking -0.025em, left aligned, two lines (Poppins bold in place of Lull's Inter Tight, which the app does not have and loads from no font service).
- **Fields:** frosted pills 54 px high with 27 px radius, a white-to-clear gradient over a navy cast, a light inner rim, white words and a 62% white placeholder; the textarea has 26 px corners; the number fields in the rules are 44 px pills.
- **Grouped parts** (check your devices, about this meeting, rules): frosted cards with 30 px corners; the microphone and camera tests are round glass keys, the pressed one in the accent.
- **Main button** ("Unirme a la reunión", "Empezar la reunión"): a 56 px dark translucent pill with a white arrow disc after the label and a soft blue glow at its right end (Lull's orange or pink glows become the app's blue), squeezing on press with the spring. The second button ("Crear una reunión", "Atrás") is a frosted outline pill.
- The white card behind the form is gone: the form sits on the main panel's glass over the page's paint.
- **Computers only** (from 761 px): there the paint makes white words readable; a phone keeps its pale card, because its panel is flat and light.

## Update (same day)
José noticed the fields' backgrounds differed a little from one another: the frosted fill let the moving paint show through, so each field took a different shade from what lay behind it. All the fields, the grouped cards and the outline button now share one nearly solid blue base (`--lobby-base`, `rgba(22, 44, 112, .78)`) under the same white gradient, so they look alike wherever they sit.

## Trial (same day)
At José's request the sections of the form (the device check, "About this meeting" and "Rules") lost their card: no background, border, blur or shadow. Their titles and fields stay. A trial: to bring the cards back, restore the rule's old background in `lobby_lull.css` (the grouped-parts block).

## Consequences
- The form no longer looks like the card of the rest of the app: it is closer to Lull (heavy type, soft pills) than to the other panels' light type.
- Title weight: Poppins bold at this size is a little less condensed than Lull's heavy face.
- Checked in Chrome at 1500 px (the join form and the create form, scrolled) and at 390 px (unchanged, as intended), with no page errors. Not checked: the entering screen (the loading animation), the create form's lower part (rules and buttons) in the final capture, other browsers, or the E2E tests that look for the old card's colours.
