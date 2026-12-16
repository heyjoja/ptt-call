# 0093 - Alone with a voice agent that is answering, she fills the panel and the paint shows behind her

- Status: deprecated (superseded by ADR 0094: the paint now sits behind the whole panel, so the spotlight no longer needs to include the agent)
- Date: 2026-12-15

## Context
ADR 0062 made the spotlight: when exactly two people are in a call, the other one fills the main panel. The wet-paint background (ADR 0092) appears only in that spotlight. In practice a person who is alone with Aimee (a voice agent, not a person) saw the classic view with the flat background, so the paint never showed. José asked for the paint also when he is alone with her.

## Decision
- The spotlight also applies when **a moderator is alone in the meeting and a voice agent is in the call answering**: she fills the panel the way the other person does in a two-person call, and the paint is drawn behind her.
- The rule uses the agent's presence in the call (`guests`), not the list of agents that were invited (`reserved`). Her card, her name and her signal behave as in ADR 0062.
- Nothing else changes: two people still give the spotlight; the whiteboard view and a shared screen still take precedence.

## Consequences
- **Aimee is in the call only while she answers** (ADR 0067, rule 1), so the spotlight appears during her answer and goes back to the classic view when she leaves. The paint therefore shows only while she is answering. If it should stay while she is on standby, that is a separate decision that would conflict with rule 1 as it is worded now.
- Checked in Chrome: alone in a meeting, with the presence of Aimee injected into the page (her answer itself was not run): the spotlight turned on, her tile filled the panel, the paint was drawn, and there were no page errors. Not checked: a real answer from her with the voice agent running, the phone layout, or the E2E tests that expect the classic view when alone.
