# 0090 - The button bar as glass: the tools in one pill, the talk button alone as a round key

- Status: accepted
- Date: 2026-12-15

## Context
José asked for the main buttons in a glass style, with the tools grouped on one side and the microphone alone, like Construct Design's "Glass tabs" component (a floating glass pill of tabs and a round key apart from it). That component is React with its CSS inside; this app is plain JavaScript and CSS, so the design and its motion were brought over, not the file. This replaces the equal-halves bar of ADR 0085, which put the talk button in the exact middle.

## Decision
- **The tools** (camera, background blur, share screen, snapshot, whiteboard, raise hand, speaker, poll, Aimee) are one glass pill (`.tools`, a toolbar): blurred, translucent white with a light edge and a soft shadow, in the app's own colours (blue icons) instead of the component's dark glass. Inside it the buttons have no card of their own; one that is on (camera, blur, screen, whiteboard, raised hand, Aimee's form) gets a soft blue lozenge instead of the solid blue it had.
- **The talk button** is a round glass key as tall as the pill, always icon only (a crossed microphone, a live one while talking); the words stay for screen readers and the tooltip, and the stage still says "hold the button below to talk". It keeps its states: green while transmitting, amber while preparing, the aura ring, the blink, the turn outline.
- **Motion** is the component's: the icons and the key squeeze on press with its spring (`cubic-bezier(.3, 1.4, .5, 1)`, 420-460 ms), colour changes take 260 ms, and reduced motion cuts them to 1 ms. The component's sliding lozenge, sounds and auto-demo were not brought: the tools are independent toggles, not one chosen tab.
- The pair is centred, 16 px apart. On a phone the pill takes the row with the key (56 px) at its right and its buttons wrap if there are many.
- All in `glass_bar.css`, loaded last so it wins over the older per-button styles; the dead rules of the equal halves were removed. New message `tools.label` names the toolbar.

## Consequences
- The talk button is no longer in the exact centre of the panel (ADR 0085's goal); the pair is.
- A first-time user sees only an icon on the key: the hint above and the tooltip carry the words. If that proves too quiet, the words can come back for people who have not pressed it yet.
- Checked in Chrome as a moderator at 1400, 900 and 390 px wide, and with the camera on and the key held (green with a live microphone). Not checked: Safari and Firefox (backdrop blur), a screen reader, or the E2E tests that look for the old layout.
