# 0027 — Telemedicine fit assessment

- Status: proposed
- Date: 2026-12-12

## Context
The owner asked what would be needed to use ptt-call for online medical consultations. The analysis is in `doctor.md`.

## Decision (proposed)
- Do not use the software with real patients in its current form. Blockers: half-duplex hold-to-talk is wrong for a
  visit, no accounts or verified identity, no consent, no vendor privacy agreements, tokens in URLs, single in-memory
  process, public tunnel without abuse controls.
- If this direction is pursued, start with **Route A** (care-team conferences, where floor control is the point) and
  only then consider **Route B** (patient visits), which needs a conversation mode, video and a compliance programme.
- Nothing is built yet; the legal analysis is generic and must be confirmed per country.

## Consequences
Adds a possible market and a compliance backlog to the plan; the access and exposure items already in ADR 0025
(Origin check, rate limit, tokens out of URLs) become prerequisites for Route A.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| Declare it HIPAA/GDPR ready after small fixes | Compliance depends on contracts, process and hosting, not only code |
| Go straight to patient consultations | A different product (full-duplex, video, scheduling) on the same media layer |

## Links
- Related: ADR 0025, ADR 0004, ADR 0012; `doctor.md`

## Revision (2026-12-13)
`doctor.md` was brought up to date (third validation and an ordered plan, phases 0 to 6). The verdict is unchanged: care-team
conferences first, no patient visits yet. New since the first assessment: the shared whiteboard helps Route A, while the voice
assistant (ADR 0052 to 0058) sends speech or text to third parties and should be off by default in clinical meetings.
