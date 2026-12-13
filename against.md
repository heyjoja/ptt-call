# against.md — ptt-call compared with other systems

**Date:** 2026-12-12 · **Status:** assessment (ADR 0033, proposed)

**How to read this.** The ptt-call column is checked against the code and the ADRs. The competitor columns are general
knowledge of public products and **were not re-verified today**: plans, limits and prices change, so confirm anything
you rely on in the vendor's documentation. Where a claim is uncertain it says "varies" or "check".

## The one-line difference
Google Meet, Teams and Zoom assume a *conversation*: everyone may talk at once, and the product helps people cope with
the overlap. ptt-call assumes a *channel*: one voice at a time, enforced by the server, with a turn limit. It is the
F1 team-radio model (ADR 0001), closer to a radio than to a video call.

## 1. Against video-meeting suites (Google Meet, Microsoft Teams, Zoom, Webex)
| Area | ptt-call | Meet / Teams / Zoom / Webex |
|------|----------|-----------------------------|
| Who can talk | One at a time; the server grants the floor, a LiveKit publish permission is the lock (ADR 0011) | Everyone, always; moderators can mute people after the fact |
| Turn length | Hard limit per meeting (default 60 s), set at creation (ADR 0021) | None |
| Interruptions | Impossible by design (queue and claim window) | Possible; "raise hand" is only a signal |
| Video, screen share, chat, recording | None (audio only) | Yes, the core product |
| Bandwidth | ~12-18 kbps per listener (ADR 0015); 53 KB first load (ADR 0031) | Much higher (video-first); audio-only modes exist |
| Slow networks | Tools-first download, adaptive timeouts, signal icon per person (ADR 0031, 0032) | Adaptive bitrate; usually needs a decent link and a large client |
| Install | None, web only, share a link (ADR 0004, 0013) | Browser or app; Meet and Teams need accounts for some features |
| Identity and access | Self-declared name, anyone with the link joins | Accounts, SSO, waiting rooms, passcodes, lobbies |
| Compliance | None yet (no audit, consent, agreements) | SOC 2 / ISO / HIPAA-eligible plans (check the plan) |
| Scale | One process, in memory plus SQLite per meeting (ADR 0030) | Hundreds to thousands of participants, global infrastructure |
| Open microphone | Moderator switch turns the room into a normal call (ADR 0028) | Default |

**Where we win:** discipline of the conversation, tiny bandwidth, no install, instant start, a floor that cannot be
broken by a rude participant.
**Where we lose:** everything around the call: identity, video, chat, recording, scale, support, compliance.

## 2. Against push-to-talk products (Zello, Teams Walkie Talkie, Discord, Mumble, Motorola WAVE)
These are our true peers.
| Area | ptt-call | PTT products |
|------|----------|--------------|
| Floor control | Server-enforced, FIFO queue with a 7 s claim window, moderator cut/give/move (ADR 0006, 0010) | Usually "first press wins" or priority by role; queues are rare |
| Turn limit | Yes, per meeting | Often a talk timeout, sometimes configurable |
| Moderators | Creator is main moderator, can appoint others | Dispatcher / admin roles, usually account-based |
| Hands and order | Raised-hand queue in open mode (ADR 0028) | Rare |
| Platform | Web only | Native apps with background audio, lock-screen PTT, hardware buttons, Bluetooth accessories |
| Phone behaviour | Wake lock and sound-unlock workarounds (ADR 0026); **not verified on real iOS or locked Android** | Built for it; works with the screen off |
| Delivery | Audio over WebRTC/LiveKit | Often a tuned PTT protocol, some with offline buffering |
| Accounts and groups | None | Contacts, channels, groups, history |

**Where we win:** zero install, the queue and the claim window, a meeting-shaped model (create, share a link, it ends).
**Where we lose:** native phone behaviour is the big one. A web page cannot keep a channel open on a locked phone the
way a native PTT app can. That is the main product risk (consciousness.md, current state).

## 3. Against emergency and mission-critical systems (MCPTT, FirstNet / TETRA-style PTT, P25 radio, CAD)
Be clear about the category: ptt-call is **not** an emergency system. It borrows the interaction pattern.
| Area | ptt-call | Mission-critical PTT / radio |
|------|----------|------------------------------|
| Availability | Single process; a restart is back in ~3 s but nothing is redundant, no CI, health check or monitoring | Redundant, certified, often with defined uptime |
| Network | Public internet, WebSocket plus WebRTC, one SFU | Dedicated or prioritised networks (QoS, pre-emption), direct mode without a network |
| Priority and pre-emption | Moderator can take the floor; no emergency override across meetings | Emergency calls pre-empt, with priority levels |
| Security | No accounts, tokens in the query string and in logs (see `doctor.md`), no end-to-end encryption | Authentication, encryption, audit, certification |
| Location, dispatch, records | None | Core features |
| Cost | Open source stack, pay only for LiveKit Cloud if used | Licences, devices, infrastructure |

**Honest verdict:** use ptt-call for *coordination where order matters* (see the care-team fit in `doctor.md`), never
as the only channel when lives depend on it.

## 4. Summary scorecard
Rough, our own judgement, 0 = absent, 3 = strong.
| Capability | ptt-call | Meet/Teams/Zoom | Zello-class PTT | MCPTT / radio |
|------------|:-:|:-:|:-:|:-:|
| Enforced one-at-a-time | 3 | 0 | 2 | 3 |
| Turn limit | 3 | 0 | 1 | 1 |
| Queue / order of speakers | 3 | 1 | 0 | 1 |
| Works with no install | 3 | 2 | 1 | 0 |
| Low bandwidth | 3 | 1 | 2 | 2 |
| Native phone / background use | 0 | 2 | 3 | 3 |
| Identity and access control | 0 | 3 | 2 | 3 |
| Video, share, chat, recording | 0 | 3 | 1 | 1 |
| Reliability and scale | 1 | 3 | 2 | 3 |
| Compliance and audit | 0 | 3 | 1 | 3 |

## 5. What this tells us to do next
Ordered by what closes the biggest gap against the strongest competitor, not by effort.
1. **Prove the phone** (ADR 0025, 0026): real iPhone and locked Android. Without it the PTT claim is unproven.
2. **Access control and identity** (open question in consciousness.md): at least a passcode per meeting, then accounts.
3. **Move tokens out of the URL and the logs**, and add an Origin check and rate limit (listed in `doctor.md`).
4. **Pick a niche.** We cannot out-feature Meet or Teams. The defensible space is *structured, low-bandwidth,
   turn-based coordination*: care-team conferences, field operations, training, shared radio-style channels.
5. **Redundancy and monitoring** before anyone treats it as more than a demo.

## What was not checked
No competitor product was tested for this document, and no feature table was refreshed from vendor pages. The
scorecard is a judgement, not a measurement. Legal and compliance remarks are generic, as in `doctor.md`.
