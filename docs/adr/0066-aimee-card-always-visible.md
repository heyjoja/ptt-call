# 0066 - Aimee's card is always visible, with a standby dot

- Status: accepted
- Date: 2026-12-14

## Context
Aimee is not in the call until a moderator calls her (ADR 0057), so her card appeared only for the few seconds she answered, and people thought she never entered. José asked for her card to always be there so the call feels like she is part of it, with a yellow dot on standby and a green one while she is acting. This supersedes ADR 0054 ("listed only once it is really there") for the listing; the dot keeps the true state.

## Decision
- In a meeting whose server has a voice agent (`reserved` in the snapshot), her card is always in the roster, in the same row as yours (`roster.js`). The yellow dot means standby: she joins when a moderator calls her by name. The green dot, pulsing, means she is in the call answering (she is in `guests`).
- The dot's words (tooltip and screen reader name) say the truth: "Aimee is on standby: she joins the call when a moderator calls her by name" / "Aimee is in the call answering". Nothing in the interface says she is listening.
- She has no signal bars, no floor and no moderator actions. The participants counter counts her only while she is in the call. Two people still make a spotlight (ADR 0062): she does not count as a person.
- On wide screens the call buttons start beyond the two cards at the bottom left.

## Consequences
- A card suggests presence; people may talk as if she heard them. The tooltip is the only place that says otherwise, and touch screens show no tooltips (ADR 0064). If that proves misleading, show the word "standby" on the card.
- No JS test runner exists in the project: this was checked in Chrome against the real server (standby, green while answering, back to standby), not by an automated test.
