# 0030 — Saved meetings: one folder and one SQLite file per meeting

- Status: accepted
- Date: 2026-12-12

## Context
A meeting lived only in the server's memory. A restart, a crash, or the idle monitor (ADR 0014) erased it: the
moderator lost the room, the appointed moderators lost their role and every raised hand was gone. The owner asked
for a `data/` folder with one folder per meeting and a `chat.sqlite` inside it, holding the call's configuration,
the people who connected, and the raised hands with their order, so that anyone, moderator included, can come back
quickly. More will be added to that file later (the name says chat).

## Decision
- **Where:** `PTT_DATA_DIR` (default `data`, relative to where the server starts; empty means memory only). Each
  meeting is `data/<code>/chat.sqlite`, the folder private to the owner (0700, file 0600). A code is checked against
  the code alphabet before it touches the file system, so no code can point outside `data/`. `data/` is git-ignored.
- **What (schema version 1, `PRAGMA user_version`):** `meeting` (code, created, turn and claim limits, duplex mode,
  ended, hash of the creator token), `participants` (name, role, hash of the session token, first and last seen,
  connected flag, number of visits) and `queue` (the raised hands with their position). Written through on every
  event (`Room.broadcast` is the one place all changes pass), in WAL mode, with parameterised queries only.
- **No secrets on disk:** the creator token and the session tokens are stored only as SHA-256 hashes (they are random
  128-bit values), and compared by hash. Names are personal data (see `doctor.md`): the folder must not be shared.
- **Coming back:** `Hub.get` loads a meeting from disk when it is not in memory (after a restart, or after the idle
  monitor dropped it). Everyone who was connected comes back as "reconnecting" (ADR 0017): their names stay taken
  and their role and hand wait for the grace period. A role is handed back **only on proof**: the creator token for
  the main moderator, the person's own session token for an appointed moderator. A plain join under the same name is
  a participant, so nobody gains a role by typing a name.
- **Tokens outlive the grace period:** a session token stays valid after the person was removed (the hash stays in the
  file) until a new session replaces it or the meeting ends, so a moderator who stepped away can resume later.
- **Ended meetings are not restored.** The floor queue and the current speaker are not restored: timers do not
  survive a restart, and a queue of absent people would block the floor; the raised hands are restored.
- A failing disk is logged and the meeting carries on from memory.

## Consequences
- A restart no longer ends meetings. The page reconnects by itself within the grace period plus 5 s (about 20 s);
  a slower restart sends people back to the lobby.
- Behaviour change to ADR 0017: with a data folder a session token no longer dies when the person is removed.
- Not done: deleting old meetings (the folder only grows; delete it by hand), encryption at rest, a retention policy,
  chat messages, and several server processes sharing one folder.
- Writes happen on the event loop (one small transaction per event): fine for rooms of dozens, to be measured.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| One SQLite for all meetings | The owner asked for a folder per meeting; one file per meeting also deletes cleanly |
| Redis or Postgres | A second service to run for a single-instance demo; revisit with several instances (ADR 0016) |
| Restore roles from the file by name | Anyone could take a free name and inherit moderator powers |
| Keep tokens in clear in the file | A copied folder would give control of the meeting |

## Links
- Related: ADR 0010, 0014, 0017, 0028, 0016, 0027 (`doctor.md`, privacy)
