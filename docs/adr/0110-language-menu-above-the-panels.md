# 0110 - The language menu above the glass panels

- Status: accepted
- Date: 2026-12-15

## Context
The language menu opens from the left rail towards the right, over the main panel. Since each panel became a glass layer with a blur (ADR 0098, 0099), every panel is its own stacking layer, and the main panel, later in the page, was painted over the rail's menu: the menu sat under the main panel. A second slip was found while checking: the rail's white words had made the second language ("English") invisible on the white menu.

## Decision
- The rail is raised above the other panels (`z-index: 40`) and its menu above the rail (41), so the menu opens over the main panel.
- The menu keeps its white card with dark words (blue for the chosen language).
- Computers only (from 761 px), where the glass layers exist.

## Consequences
- Checked in Chrome at 1500 px by opening the menu: the point at its centre belongs to the menu, both languages are readable, and there were no page errors. Not checked: choosing a language from the open menu in the test (it uses the same buttons as before), a phone, other browsers.
- Any new pop-up that opens out of a glass panel has the same trap and needs its panel raised too.
