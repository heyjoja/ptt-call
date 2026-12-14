# 0075 - Check the microphone and the camera before joining

- Status: accepted
- Date: 2026-12-14

## Context
José: before entering the call, the person can check that their microphone and camera work.

## Decision
- The lobby card has a "Check your devices" block (`devices.js`, `check.css`) with two tests, each an icon button (a microphone, a camera) that starts and stops it; its words ("Test my microphone", "Stop the microphone test") are its tooltip and accessible name, and a line under the block says nothing is recorded or sent.
- **Microphone**: opens it, shows its level as a bar and says "Your microphone works: we hear you" the first time the level goes above a small threshold.
- **Camera**: opens it and shows a mirrored preview, saying "Your camera works. Only you see this picture."
- **Nothing leaves the device**: the sound and the picture are only shown on this page, and the tooltips say so. Both devices are let go as soon as the test is stopped, when the call is entered (`showView`) and when the page is hidden.
- **Errors in plain words**: refused by the browser (with how to allow it), no device found, the device busy, or a connection that is not secure (the browser only opens them on https or localhost).
- A permission granted here is the browser's, so the call does not ask again.

## Consequences
- The test uses whatever device the browser picks by default. There is no way yet to choose another microphone or camera, and the call also uses the default ones, so what is tested is what is used.
- The speakers are not tested (no sound is played).
- The lobby card is taller; the panel scrolls when the preview does not fit.
- Checked in Chrome with fake devices (the bar moves, the preview has frames, both stop when stopped and when joining) and with the permission refused. Not checked: a real microphone or camera, a phone, or Safari's own prompts.
