# 0009 - Real-browser E2E tests (Playwright + Chrome)

**Status:** accepted
**Date:** 2026-12-11
**Spec:** plan.md
**Deciders:** José Martínez

## Context
Server and unit tests passed while the demo page had a UI-wiring bug (two elements shared an
id, so the queue list never rendered). Only a real browser run found it.

## Decision
- Add `playwright` as a dev dependency and drive the system's Google Chrome (`channel="chrome"`),
  so no browser download is needed.
- E2E tests live in `tests/e2e/`, marked `e2e`, and are excluded from the default `uv run pytest`
  (`-m 'not e2e'`). Run them with `uv run pytest -m e2e --no-cov`.
- The suite starts its own server on a free port with short limits (claim 2 s, beat 3 s) and uses
  two isolated browser contexts: desktop `ana` and iPhone-sized `bob`, in a unique room per test.
- Each test fails if the browser logged a JS error or a failed resource.
- If Chrome is missing the tests are skipped, not failed.

## Consequences
- UI regressions (ids, labels, key handling, heartbeat, blur) are caught automatically.
- ~20 s extra, run on demand or in CI where Chrome exists; not part of the 80% coverage gate
  (the server runs in a subprocess).
- Only Chrome is covered; Safari, Firefox and physical phones are not.

## Alternatives Considered

| Option | Pros | Cons | Why Not |
|--------|------|------|---------|
| Playwright-managed Chromium | Reproducible in CI | ~150 MB download | Chrome already installed; revisit for CI |
| Unit-testing the JS (jsdom) | Fast | Misses real key/focus/WebSocket behavior | Does not reproduce the bug class |
| Manual checks only | No setup | Regressions slip through | Already happened once |

## Links
- Supersedes: N/A
- Related: 0005, 0006, 0007, 0008
