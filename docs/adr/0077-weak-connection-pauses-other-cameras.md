# 0077 - A weak connection pauses the other people's cameras

- Status: accepted
- Date: 2026-12-14

## Context
José: when somebody with a bad connection is sharing their camera, the cameras of the other participants should not be sent to that person, to save their network. For that person, getting their own camera out matters more than receiving everybody else's.

## Decision
- **When.** While a person's own camera is on **and** their connection is judged weak, the page unsubscribes from every other person's camera (`saver.js`, `RemoteTrackPublication.setSubscribed(false)`). Sound and shared screens keep coming; only cameras are paused. Everybody else is unaffected, and they keep receiving the weak person's camera.
- **What counts as weak.** Either LiveKit judges the person's own connection `poor` or `lost` (its connection-quality event, from real packet loss and bitrate) or the round trip measured on the page's own heartbeat is above the "fair" limit of ADR 0031 (1200 ms, the "Weak link" chip).
- **Hysteresis.** Checked every 2 s: the cameras are paused after 2 weak checks in a row (4 s) and come back only after 10 good checks in a row (20 s), so a link that flaps does not make pictures come and go. Turning the camera off brings them back at once; turning it on while the link is already weak pauses them before the camera is published, so the first frames do not compete with them. A camera that appears while paused is not subscribed.
- **Told, not silent.** A notice under the header says "Weak connection: the other cameras are paused so yours can get through", with the reason in its tooltip. The tiles of the paused people show their initials again.

## Consequences
- The person decides nothing: it is automatic. There is no button yet to see the cameras anyway, and no setting for the thresholds.
- Shared screens are not paused although they can be as heavy as cameras; the decision is that what people are presenting should still arrive. A weak connection that also receives a screen may still struggle.
- Only the receiving side is changed. The weak person's own camera is still sent at the same 640x480 at 24 fps: lowering its quality when the link is weak is a separate step that has not been done.
- LiveKit's quality comes only after it has measured something, so the first seconds after joining rely on the heartbeat's round trip.
- Checked in Chrome with three people and fake cameras: a forced poor judgement with the camera on removes both other cameras from that page within seconds and shows the notice, while the others keep receiving that person's camera and see no notice; turning the camera off brings them back, turning it on again while weak pauses them at once, and after 26 s of good judgement they return. Not checked: a really bad network (the judgement was forced by a test hook), a phone, or how long LiveKit takes to say `poor` in practice.
