# 0028 — Open-microphone switch (full duplex)

- Status: accepted
- Date: 2026-12-12

## Context
Floor control (one speaker at a time) is the product's point, but some meetings need a normal conversation, and
`doctor.md` (ADR 0027) found that a consultation cannot work with hold-to-talk. The owner asked for a switch: when it
is on, anyone can open their microphone and leave it open, so everybody can talk at the same time.

## Decision
- A per-meeting flag `duplex` (default off), in every snapshot. Only moderators change it (`duplex` message with `on`,
  role-checked like the other moderator powers, event `duplex`).
- **Turning it on** clears the floor (holder, pending claim and queue) and tells the audio layer that everyone present
  may publish: `RoomAudio.open_to(users)` grants the microphone permission in LiveKit to each member, and the room
  calls it on every broadcast, so someone who joins while it is on is granted at once. **Turning it off** revokes them
  all, so the lock is back in LiveKit and not only in the page.
- While on, `take` and `queue` are denied: nothing is taken, the microphones are open.
- The page: the talk button becomes a tap-to-open / tap-to-mute microphone switch (Space taps too), the raised hand is
  hidden, the stage reads "Open conversation", the rules card explains it, and moderators get a checkbox in their
  panel. Microphones always close when the mode ends or the connection drops.
- `NullAudio` moved to `null_audio.py` (the audio module reached 11 functions, over the quality gate).

## Revision (same day)
The moderator control is a visual switch (`role="switch"`, default off). In open mode the main button reads **Talk**
(tap: the microphone stays open and the button reads "Talking: tap to mute"; tap again to close). With the switch off
the button is the normal push-to-talk, with every rule of the floor (queue, turn limit, claim window).

## Revision 2 (same day): the raised hand in open mode
While the microphones are open the hand button stays but means only "I want to speak". It lines you up in an ordered
list of raised hands (`hands.py`), shown in the same panel (now titled "Raised hands") and in the snapshot's `queue`
field, but it never gives the floor, never opens or closes a microphone and never expires. A moderator can reorder or
remove hands; "Give floor" does not apply and is ignored. Lowering is by tapping the hand again (or a moderator).
Opening or closing the mode clears every hand; with the switch off the hand is the floor queue exactly as before.
Not decided: lowering a hand automatically when the person speaks (there is no per-person speaking signal yet).

## Consequences
- The server still decides who may publish, but in this mode that is "everyone", so nothing stops two people talking
  over each other: that is the point of the switch.
- Turn limits do not apply while it is on; the stage cannot say who is talking (no per-person speaking indicator).
- A reconnection while it is on comes back with the microphone closed, by design.
- Larger meetings cost more: every listener receives every open microphone (the bandwidth budget of ADR 0015 is per
  speaker). Not measured with several open microphones.
- The mode is chosen during the meeting, not at creation (ADR 0021 covers the turn rules only).

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Choose duplex only when creating the meeting | The owner asked for a switch; a meeting often alternates |
| Let each participant opt out of the lock | Would break the server-enforced guarantee of ADR 0001 in floor mode |
| Keep the floor but with several speakers | Changes the meaning of the floor and its queue |

## Links
- Related: ADR 0001, 0010, 0011, 0015, 0027; `doctor.md`
