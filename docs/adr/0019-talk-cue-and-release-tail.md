# 0019 - A cue before speaking and a tail after letting go

**Status:** accepted
**Date:** 2026-12-12
**Spec:** plan.md (Part 1 client, Part 2 audio)
**Deciders:** José Martínez

## Context
Two complaints from real use: holding the talk button and speaking at once loses the first words, and
letting go cuts the audio at that instant even though the last words are still on their way. Both come
from latency the page did not hide.

## Measurements
Time after pressing (2026-12-12, Chrome with its fake microphone, LiveKit Cloud, 6 turns in a row):

| Stage | 1st turn | Median, later turns | Worst, later turns |
|-------|----------|---------------------|--------------------|
| Floor granted | 434 ms | 131 ms | 152 ms |
| Microphone published in LiveKit | 702 ms | 376 ms | 393 ms |
| Listener subscribed | 858 ms | 533 ms | 546 ms |
| First audio at the listener | 924 ms | 577 ms | 602 ms |

The listener hears the first audio about 200 ms after the microphone is published, and the first turn takes
close to a second: the "one second" the owner felt.

## Decision
- **Cue.** Once the floor is granted the button reads "Wait..." (amber). When the microphone is published in
  LiveKit **plus 300 ms** (`SETTLE_MS`) it turns green and reads "Speak now", with a short vibration on phones.
  It is data-driven, not a fixed second: about 650 ms on a normal turn, about 970 ms on the first one. Without
  LiveKit configured there is nothing to wait for and the cue is immediate. If the microphone cannot be
  published (about 8 s of retries) the button says "Microphone problem: let go and try again".
- **Tail.** After letting go the page keeps the floor and the microphone for **600 ms** (`TAIL_MS`) and shows
  "Finishing..."; pressing again in that time cancels the release and keeps talking; heartbeats continue.
  Both constants live in the page (`ptt.js`, `audio.js`).
- **Server breaker retuned.** The first measurement run showed one LiveKit Cloud call exceeding the 2 s limit,
  followed by several turns without sound: a single failure opened a 5 s cooldown (ADR 0016). The breaker now
  opens after **two failures in a row** (`trip_after`) for 3 s, and a success, or a "participant not found"
  answer, resets the count. The page also keeps trying to publish for about 8 s instead of 3.

## Consequences
- Verified live through LiveKit Cloud: the cue came after 968 ms (first turn) and a median of 654 ms, and in
  5 of 5 turns the listener was already receiving audio when it showed; 300 ms after letting go the floor was
  still held and audio still flowing. Verified in real Chrome by E2E flows, and by breaking each piece.
- The floor is released 600 ms later, so the next person's 7 s claim window starts after the tail.
- The tail is a page behavior, not enforcement: a modified client could skip it, which only hurts that speaker.
- **LiveKit Cloud answers "participant not found" in about 1.1 s** (30 of 30 calls, against about 0.1 s for a
  real participant). That is why the call timeout stays at 2 s: a 1 s limit would count every "not found" as a
  failure and block the next speaker's grant. It also means revoking someone who already left delays the next
  grant by about a second.
- Not measured: a real microphone (device wake-up is usually slower than the fake one), phones, bad networks.
  The first time a browser asks for microphone permission the button keeps saying "Wait..." while the turn
  clock runs; asking for it earlier is still open (plan.md).
- The cue is visual (and a vibration on Android); a beep would be picked up by the open microphone.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| A fixed 1 s wait | Trivial | Adds a second even when the microphone is live in 0.4 s | Measured readiness is better |
| Open the microphone ahead of time | Removes device start-up | An always-on recording indicator, battery, and publishing needs the grant anyway | Privacy and the lock |
| Publish permission for everybody, muted | Faster start | Breaks the lock (ADR 0011) | The SFU must be the enforcement point |
| Release delay on the server | Cannot be skipped | The server would hold the floor for a client that already stopped | Simpler and safer in the page |

## Links
- Supersedes: the cooldown values of ADR 0016
- Related: 0006, 0008, 0011, 0015, 0016
