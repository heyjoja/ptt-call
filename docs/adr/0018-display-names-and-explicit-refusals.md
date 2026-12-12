# 0018 - Real names, and a reason for every refusal

**Status:** accepted
**Date:** 2026-12-12
**Spec:** ADR 0005 (the signaling protocol), ADR 0017
**Deciders:** José Martínez

## Context
People on other networks could load the page but never join. The tunnel's request log showed their
WebSocket handshakes answered with **403**, while the page itself loaded fine. Every rejected attempt had a
name with a space, one also an accent. The server only allowed `[A-Za-z0-9_-]` (1-32 characters), and a
parameter that fails validation is rejected before the connection is accepted, which a browser sees as a
bare 403 with no reason: the page just said "disconnected". All tests used names like `ana` and `bob`, so
nothing caught it.

## Decision
- **A display name** is 1-32 characters: letters, numbers and combining marks of any script, plus space,
  `.`, `_`, `'`, `-` and the typographic `'`; it must start with a letter or number, and may not contain
  control or invisible characters or markup. The server composes accents (NFC) and trims the edges before
  checking; the page does the same before connecting and shows the result in the name field.
- **Join parameters are checked after the connection is accepted**, not by the request validator, so every
  refusal is a WebSocket close with its own code and reason: 4400 invalid name (new), 4404 meeting not found,
  4403 invalid creator token, 4412 expired session, 4409 name taken, plus the existing 4410/4411.
- The page maps each code to a sentence, including 4400 ("use letters, numbers, spaces and . _ ' -"), and
  says "could not reach the meeting: check your connection" when the handshake itself fails.
- Meeting codes pasted with spaces around them still work (the page trims them).
- Machine-made values (meeting codes, tokens) keep their strict pattern where they are generated; incoming
  token comparisons are done on bytes, because `compare_digest` rejects non-ASCII text.

## Consequences
- Names such as "Juan Pérez" or "李雷" work; names stay out of markup because the page only uses `textContent`.
- **Names are still not identity.** Lookalike characters from other scripts can imitate someone; a unique,
  authenticated identity needs the access model that is still an open question in plan.md.
- Emoji and some invisible joiners used in a few scripts are refused.
- A malformed meeting code in the WebSocket path is now "meeting not found" instead of a 403.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Keep ASCII and tell people | No change | Excludes ordinary Spanish names | The product is for everyone, not for engineers |
| Allow any string | Simplest | Control characters, spoofing with invisible text, markup in other clients | A short allow-list is safer |
| Keep request-level validation, only change the pattern | Small | Every future refusal is still a bare 403 | The silent failure was the real problem |
| Validate only in the browser | Instant feedback | Anyone can bypass it, and other clients | The server stays the authority |

## Links
- Supersedes: the `[A-Za-z0-9_-]` rule for user names in ADR 0005
- Related: 0005, 0010, 0017
