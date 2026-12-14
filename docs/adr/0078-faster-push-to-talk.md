# 0078 - Faster push-to-talk and no "Waiting" on the button

- Status: accepted
- Date: 2026-12-14

## Context
José: take the word "Waiting" off the microphone button; people complain about how long it takes to start talking; make it faster without cutting the person's voice and without it feeling like lag, perhaps waiting only a moment between speaking and closing the voice, above all with push-to-talk.

## Measurements
The same turn, Chrome with its fake microphone and LiveKit Cloud, six turns, from the press to the green "Speak now" cue (median of the later turns) and, on the other person's page, to being subscribed to the speaker:

| | Before | After |
|---|---|---|
| Green "Speak now" cue | about 605 ms (first turn 860) | about 460 ms (first turn about 480) |
| Listener subscribed to the speaker | about 575 ms | about 455 ms |
| Floor released after letting go | always 600 ms | 150 to 220 ms in the test |

## Decision
- **The word goes.** On the button the states that said "Waiting…" (the press is travelling, the microphone is getting ready, in the queue) show the icon alone, in its colour. The words stay in the button's text, tooltip and accessible name for screen readers (`#ptt.wordless`, `font-size: 0`); the button keeps its width so nothing jumps under the finger. "Speak now", "Finishing…" and the others still show.
- **Open the microphone at the press.** The device opens (`createLocalAudioTrack`) the moment the button goes down, while the server is still answering, instead of after the floor is granted; and it is kept open for 3 s after a turn so a quick next turn costs nothing. Before, the page asked for the device only after the grant and again on each retry.
- **Publish as soon as the permission arrives.** The publish waits for LiveKit's `ParticipantPermissionsChanged` event (or 100 ms) instead of a fixed 200 ms between tries.
- **A shorter cue wait.** The green cue comes 160 ms after the microphone is published (was 300 ms): the measured time for a listener to subscribe. Speaking at the cue is heard.
- **A tail that follows the voice.** After letting go the floor and the microphone stay at least 150 ms; past that only while the person is still speaking (no quiet for 120 ms), up to the old 600 ms (`ptt.js`, `mic_level.js` measures on the device only). A person who lets go mid-word keeps the floor until the word ends; one who had already finished frees it after 150 ms. If the level cannot be measured the tail is the longest it can be, never shorter without knowing.

## Consequences
- The microphone device stays open for 3 s after each turn (the browser's recording sign too), and from the press even if the floor is then not granted (it is let go after 3 s).
- The cue still follows the server: about 130 ms for the grant and LiveKit's publish. What is left of the wait is the network. The two further steps would be to send the floor grant at the same time as LiveKit's permission (today the server waits for the permission first, so a client never publishes without it) and to keep every speaker's track subscribed but silent so listeners need no subscription round trip; both change how the floor is locked (ADR 0011) and were not done.
- The tail's thresholds (150, 120 and 600 ms; a level of 0.01) are tuned with a fake beep, not with real voices: whispering may end the tail early. They are one line each in `ptt.js` and `mic_level.js`.
- The two E2E tests that waited 250 ms "inside the tail" now wait 60 ms. E2E tests were not run for this change (José's preference is that the tests are run only when he asks).
