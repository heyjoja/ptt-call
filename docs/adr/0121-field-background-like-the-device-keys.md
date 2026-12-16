# 0121 - The fields' background like the microphone and camera keys

- Status: accepted
- Date: 2026-12-15

## Context
José asked for the fields' background (name, meeting code, title, agenda, numbers) to match the microphone and camera keys of the device check: a clear glass fill, no tint and no blur, with a light rim.

## Decision
- The fields use the device keys' fill: `rgba(255, 255, 255, .18)`, with their rim (`inset 0 0 0 1px rgba(255,255,255,.3)`) and top highlight (`rgba(255,255,255,.4)`). The navy base and the blur added in ADR 0117 are removed from the fields only. The grouped sections, the outline button and the main button keep their own backgrounds.
- Computers only (from 761 px), in `lobby_lull.css`.

## Consequences
- Fields are lighter than the sections around them and pick up the paint's colour, the same way the device keys do.
- Checked in Chrome by reading the computed backgrounds: the field and the key both resolve to `rgba(255, 255, 255, 0.18)`. Not checked: the look on the lightest part of the paint, the phone, other browsers.
