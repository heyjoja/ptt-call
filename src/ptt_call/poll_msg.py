"""The poll fields a client message may carry, checked before anything reads them (ADR 0073)."""

from typing import Annotated

from pydantic import BaseModel, Field

from ptt_call.polls import MAX_OPTIONS

POLL = {"poll_open", "poll_close", "poll_hide", "poll_vote", "poll_me"}
POLL_NEEDS = {"poll_open": ("question", "options"), "poll_vote": ("option", "ballot")}


class PollFields(BaseModel):
    question: str | None = Field(default=None, min_length=1, max_length=160)
    options: list[Annotated[str, Field(max_length=80)]] | None = Field(
        default=None, min_length=2, max_length=MAX_OPTIONS
    )
    allow_change: bool | None = None  # may people change their vote?
    option: int | None = Field(
        default=None, ge=0, lt=MAX_OPTIONS
    )  # poll_vote: the option's position
    ballot: str | None = Field(
        default=None, min_length=16, max_length=64, pattern=r"^[A-Za-z0-9_-]+$"
    )  # poll_vote: a secret that only the voter's browser keeps
