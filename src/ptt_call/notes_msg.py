"""The notes field a client message may carry, checked before anything reads it (ADR 0074)."""

from pydantic import BaseModel, Field

NOTES = {"notes_set"}
NOTES_NEEDS = {"notes_set": ("html",)}


class NotesFields(BaseModel):
    html: str | None = Field(
        default=None, max_length=120_000
    )  # cleaned by the server before it is kept or shared
