# 0033 — Competitive comparison (against.md)

- Status: proposed
- Date: 2026-12-12

## Context
The owner asked for a document comparing ptt-call with other systems on the market: video suites (Google Meet, Teams,
Zoom), push-to-talk products (Zello, Teams Walkie Talkie, Discord) and emergency or mission-critical radio systems. The
analysis is in `against.md`.

## Decision (proposed)
- Position ptt-call as a structured, low-bandwidth, turn-based coordination channel, not as a Meet or Teams
  replacement and not as an emergency system.
- Treat the phone (real iOS and locked Android), access control and token exposure as the gaps that matter most against
  the closest competitors (native PTT apps).
- Nothing is built from this; the competitor columns come from general knowledge and were not re-verified.

## Consequences
Adds a market framing to the plan. The backlog order in `against.md` reuses ADR 0025, 0026 and `doctor.md`.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Compete feature by feature with video suites | Video, chat, recording and scale are a different product and a much larger team |
| Claim emergency-grade use | No redundancy, identity, encryption or certification |

## Links
- Related: ADR 0001, 0004, 0025, 0026, 0027; `against.md`, `doctor.md`
