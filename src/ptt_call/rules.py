"""The rules a meeting is created with (ADR 0021): how long a turn lasts and how long you have to start it."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ptt_call.store_types import About

TURN_RANGE = (5, 3600)  # seconds a speaker may hold the floor
CLAIM_RANGE = (1, 120)  # seconds someone called from the queue has to start
MAX_TOPICS = 20  # the agenda of a meeting (ADR 0080)


class Rules(BaseModel):
    """Both are optional: what is left out falls back to the server's defaults."""

    turn_limit: float | None = Field(default=None, ge=TURN_RANGE[0], le=TURN_RANGE[1])
    claim_limit: float | None = Field(
        default=None, ge=CLAIM_RANGE[0], le=CLAIM_RANGE[1]
    )
    title: str | None = Field(
        default=None, max_length=80
    )  # optional: shown in the header and the browser tab
    agenda: list[Annotated[str, Field(max_length=120)]] | None = Field(
        default=None, max_length=MAX_TOPICS
    )  # optional: the topics of the meeting, in order

    mode: Literal["open", "ptt"] | None = (
        None  # how the meeting starts: open microphones, or push to talk (ADR 0124); left out = push to talk, as before
    )

    def about(self) -> About:
        """The title and the topics, trimmed; empty lines are not topics."""
        topics = tuple(t.strip() for t in self.agenda or () if t.strip())
        return About((self.title or "").strip(), topics)
