# 0025 — Phone readiness and exposure backlog

- Status: proposed
- Date: 2026-12-12

## Context
A review of `plan.md` against the code found that the product is a walkie-talkie used on phones, yet its riskiest
behaviour has only been seen on emulation. All real defects so far (ADR 0018, 0019, 0024) were reported by people on
real phones and networks.

## Decision (proposed order)
1. **Phone P0 (DONE, ADR 0026):** request a Screen Wake Lock while in a meeting (with a visible hint where unsupported); unlock remote
   audio explicitly on iOS Safari (`startAudio` inside the join gesture); make a press that cannot be sent say so
   ("not connected", vibration) instead of vanishing.
2. **Product P1:** a Leave button; main-moderator handover; a written real-phone checklist (iOS Safari, Android Chrome,
   mobile data, wifi-to-data switch, locked screen).
3. **Exposure P1 (tokens in the server log verified 2026-12-12; creating meetings is unlimited and each costs ~192 KB on disk):** WebSocket Origin check, rate limit on `POST /meetings`, keep the resume token out of URLs.
4. **Safety net P2:** audit E2E waits that ignore `Client.until`'s result; make a timeout fail where a check is meant.
5. **Production P2:** CI, container, health check, logs (milestone 6).

## Consequences
Nothing changes in the code yet. Items 1 and 2 are expected to find more bugs; each one gets its own ADR when built.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Keep phone testing at P3 | Contradicted by the evidence: every real bug came from a phone |
| Native app for background audio | Out of scope; ADR 0004 keeps the product web-only |

## Links
- Related: ADR 0016, 0018, 0019, 0023, 0024; plan.md ("Gaps found in the 2026-12-12 review")
