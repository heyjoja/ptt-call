"""The whiteboard fields a client message may carry, checked before anything reads them (ADR 0044)."""

from typing import Annotated, Self

from pydantic import BaseModel, Field, model_validator

from ptt_call.whiteboard import COLORS, LIMIT, MAX_TEXT, SHAPES, TEXT

BOARD = {"wb_pts", "wb_stroke", "wb_erase", "wb_undo", "wb_move", "cursor"}
BOARD_NEEDS = {
    "wb_pts": ("points", "color", "width"),
    "wb_stroke": ("points", "color", "width"),
    "wb_erase": ("id",),
    "wb_move": ("id", "dx", "dy"),
    "cursor": ("x", "y"),
}


class BoardFields(BaseModel):
    points: list[Annotated[int, Field(ge=-LIMIT, le=LIMIT)]] | None = Field(
        default=None, min_length=2, max_length=1024
    )  # x0, y0, x1, y1, ...
    color: int | None = Field(default=None, ge=0, lt=COLORS)
    width: int | None = Field(default=None, ge=1, le=24)
    kind: int | None = Field(
        default=None, ge=0, le=TEXT
    )  # pen, line, rectangle, circle or text (ADR 0068)
    words: str | None = Field(
        default=None, min_length=1, max_length=MAX_TEXT
    )  # kind text: what it says
    dx: int | None = Field(
        default=None, ge=-2 * LIMIT, le=2 * LIMIT
    )  # wb_move: how far a shape or text slides
    dy: int | None = Field(default=None, ge=-2 * LIMIT, le=2 * LIMIT)
    x: int | None = Field(default=None, ge=-LIMIT, le=LIMIT)
    y: int | None = Field(default=None, ge=-LIMIT, le=LIMIT)

    @model_validator(mode="after")
    def _points_come_in_pairs(self) -> Self:
        if self.points is not None and len(self.points) % 2:
            raise ValueError("points come in x, y pairs")
        return self

    @model_validator(mode="after")
    def _a_shape_or_a_text_has_what_it_needs(self) -> Self:
        count = len(self.points or ())
        if self.kind in SHAPES and count != 4:
            raise ValueError("a shape has four numbers")
        if self.kind == TEXT and (count != 2 or self.words is None):
            raise ValueError("a text has one place and its words")
        if self.kind != TEXT and self.words is not None:
            raise ValueError("only a text has words")
        return self
