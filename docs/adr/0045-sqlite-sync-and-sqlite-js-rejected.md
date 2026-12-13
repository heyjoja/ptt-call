# 0045 - sqlite-sync and sqlite-js for the whiteboard: rejected

- Status: deprecated
- Date: 2026-12-13

## Context
The owner proposed `sqliteai/sqlite-sync` and `sqliteai/sqlite-js` as essential for a shared whiteboard saved in one
file per meeting. Both READMEs were read on 2026-12-13 (Apache-2.0, active).

## Decision
Not used in ADR 0044.
- **sqlite-sync** keeps a SQLite copy in every client (WASM in a browser) and syncs it through SQLite Cloud or a
  self-hosted PostgreSQL with the CloudSync service, by calling `cloudsync_network_sync()` (polling). It cannot share one
  file that the server holds, it is not real time, and it cannot carry cursors, which are not data and must not be
  stored. It would add a backend and a dependency, and `data/<code>/whiteboard.sqlite` would stop being the one truth.
- **sqlite-js** adds JavaScript functions (scalars, aggregates, collations) inside SQLite. A whiteboard needs none.
- With the server as the single writer there is nothing to merge: it orders every change.

## Consequences
Revisit sqlite-sync only if an offline-first board is wanted (drawing without a connection and merging later).

## Links
- Related: ADR 0044, ADR 0030.
