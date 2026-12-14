"""The poll of one meeting: one at a time, counts shared with everybody, votes secret (ADR 0073)."""

import hashlib
from typing import NamedTuple

from ptt_call.poll_store import PollStore

MAX_OPTIONS = 12
MAX_POLLS = 20  # per meeting: every poll is saved


class Poll(NamedTuple):
    id: int
    question: str
    options: tuple[str, ...]
    allow_change: bool


class Polls:
    def __init__(self, db: PollStore | None = None, salt: str = "") -> None:
        self._db, self._salt = db, salt
        self._poll: Poll | None = None
        self._status = (
            "hidden"  # open: takes votes; closed: shows its result; hidden: not shown
        )
        self._ballots: dict[
            str, int
        ] = {}  # hash of a person's secret -> their option; it says nobody's name
        self._voters: set[str] = (
            set()
        )  # hash of (poll, name): who has voted, never for what
        self._next = db.next_id() if db else 1
        if db and (saved := db.load()):
            self._poll = Poll(
                saved.id, saved.question, saved.options, saved.allow_change
            )
            self._status, self._ballots, self._voters = (
                saved.status,
                saved.ballots,
                saved.voters,
            )

    def open(self, question: str, options: list[str], allow_change: bool) -> bool:
        """A new poll replaces the last one. False when the question or the options are not usable."""
        question, kept = (
            question.strip(),
            tuple(o.strip() for o in options if o.strip()),
        )
        if not question or not 2 <= len(kept) <= MAX_OPTIONS or self._next > MAX_POLLS:
            return False
        if self._db and self._poll:
            self._db.set_status(self._poll.id, "hidden")
        self._poll, self._status = (
            Poll(self._next, question, kept, allow_change),
            "open",
        )
        self._ballots, self._voters, self._next = {}, set(), self._next + 1
        if self._db:
            self._db.add(self._poll.id, question, kept, allow_change)
        return True

    def vote(self, user: str, option: int, secret: str) -> str:
        """'ok', or why not: 'closed', 'invalid' (no such option) or 'voted' (already, and no change possible)."""
        poll = self._poll
        if poll is None or self._status != "open":
            return "closed"
        if not 0 <= option < len(poll.options):
            return "invalid"
        ballot, voter = self._hash(secret), self._hash(f"{poll.id}:{user}")
        if ballot not in self._ballots and voter in self._voters:
            return "voted"  # voted before, and has no ballot to change it with
        if ballot in self._ballots and not poll.allow_change:
            return "voted"
        self._ballots[ballot] = option
        self._voters.add(voter)
        if self._db:
            self._db.ballot(poll.id, ballot, option)
            self._db.voter(poll.id, voter)
        return "ok"

    def close(self) -> bool:
        return self._move("open", "closed")

    def hide(self) -> bool:
        return (
            self._move(self._status, "hidden")
            if self._poll and self._status != "hidden"
            else False
        )

    def has_voted(self, user: str) -> bool:
        return (
            self._poll is not None
            and self._hash(f"{self._poll.id}:{user}") in self._voters
        )

    def public(self) -> dict[str, object] | None:
        """What everybody is told: the question, the options, the counts. Nothing about any voter."""
        if self._poll is None or self._status == "hidden":
            return None
        counts = [0] * len(self._poll.options)
        for option in self._ballots.values():
            counts[option] += 1
        return {
            "id": self._poll.id,
            "question": self._poll.question,
            "options": list(self._poll.options),
            "allow_change": self._poll.allow_change,
            "status": self._status,
            "counts": counts,
            "total": sum(counts),
        }

    def poll_id(self) -> int | None:
        return self._poll.id if self._poll else None

    def _move(self, was: str, now: str) -> bool:
        if self._poll is None or self._status != was:
            return False
        self._status = now
        if self._db:
            self._db.set_status(self._poll.id, now)
        return True

    def _hash(self, text: str) -> str:
        return hashlib.sha256(f"{self._salt}:{text}".encode()).hexdigest()
