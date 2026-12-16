# 0125 - Using ptt-call for classes and for startups (assessment, not built)

- Status: proposed
- Date: 2026-12-15

## Context
José asked what would be added so the system could be used for classes, and for startups. Like `doctor.md` (ADR 0027), the answer is a written assessment, not code.

## Decision
Nothing is built. Two documents record the ideas: `class.md` (attendance, a class that survives, breakout groups, quiz polls, written questions, live captions, big-class mode, student-facing Aimee) and `startup.md` (team rooms with talk-time balance and action items, pitch mode, customer-interview markers, organizer accounts, calendar, webhook). Each ends with the smallest first step to try: attendance times plus a permanent class link, and a talk-time summary plus a "meeting ended" webhook.

## Consequences
- Both lists are judgement, not feedback from teachers or founders; market size and prices were not researched.
- Anything built from them needs its own ADR. Student-facing Aimee must respect ADR 0067 (the owner approves any change that raises the cost of a call).
- Blockers named in both: no accounts or consent flow, minors' data, and LiveKit billing per connected person (ADR 0088).

## Links
- Related: ADR 0027, 0067, 0084, 0087, 0088, 0089, 0124.
