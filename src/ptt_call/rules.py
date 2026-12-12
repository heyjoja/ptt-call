"""The rules a meeting is created with (ADR 0021): how long a turn lasts and how long you have to start it."""

from pydantic import BaseModel, Field

TURN_RANGE = (5, 3600)  # seconds a speaker may hold the floor
CLAIM_RANGE = (1, 120)  # seconds someone called from the queue has to start


class Rules(BaseModel):
    """Both are optional: what is left out falls back to the server's defaults."""

    turn_limit: float | None = Field(default=None, ge=TURN_RANGE[0], le=TURN_RANGE[1])
    claim_limit: float | None = Field(
        default=None, ge=CLAIM_RANGE[0], le=CLAIM_RANGE[1]
    )
