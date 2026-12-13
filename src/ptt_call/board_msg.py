"""The whiteboard fields a client message may carry, checked before anything reads them (ADR 0044)."""

from typing import Annotated, Self

from pydantic import BaseModel, Field, model_validator

from ptt_call.whiteboard import COLORS, LIMIT

BOARD = {"wb_pts", "wb_stroke", "wb_erase", "wb_undo", "cursor"}
BOARD_NEEDS = {
    "wb_pts": ("points", "color", "width"),
    "wb_stroke": ("points", "color", "width"),
    "wb_erase": ("id",),
    "cursor": ("x", "y"),
}


class BoardFields(BaseModel):
    points: list[Annotated[int, Field(ge=-LIMIT, le=LIMIT)]] | None = Field(
        default=None, min_length=2, max_length=1024
    )  # x0, y0, x1, y1, ...
    color: int | None = Field(default=None, ge=0, lt=COLORS)
    width: int | None = Field(default=None, ge=1, le=24)
    x: int | None = Field(default=None, ge=-LIMIT, le=LIMIT)
    y: int | None = Field(default=None, ge=-LIMIT, le=LIMIT)

    @model_validator(mode="after")
    def _points_come_in_pairs(self) -> Self:
        if self.points is not None and len(self.points) % 2:
            raise ValueError("points come in x, y pairs")
        return self
