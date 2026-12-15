"""Turning what each person said into one ordered transcript (ADR 0088)."""

import json
import re
from datetime import UTC, datetime
from typing import NamedTuple

NAME = re.compile(
    r"(\d{4}-\d{2}-\d{2}T\d{6})-(.+)\.ogg$"
)  # what LiveKit wrote: <time>-<person>.ogg, the time in UTC
JOIN_WITHIN = 8.0  # seconds: two turns of one person this close are one paragraph


class Said(NamedTuple):
    person: str
    start: datetime
    text: str
    language: str = ""


def parse_name(key: str) -> tuple[datetime, str] | None:
    """When a recording started and whose it is, or None if the name is not one of ours."""
    found = NAME.search(key.rsplit("/", 1)[-1])
    if not found:
        return None
    return datetime.strptime(found[1], "%Y-%m-%dT%H%M%S").replace(tzinfo=UTC), found[2]


def merge(said: list[Said]) -> list[Said]:
    """In time order; the turns of one person a few seconds apart become one line."""
    out: list[Said] = []
    for turn in sorted(said, key=lambda s: s.start):
        last = out[-1] if out else None
        if (
            last
            and last.person == turn.person
            and (turn.start - last.start).total_seconds() <= JOIN_WITHIN
        ):
            out[-1] = last._replace(text=f"{last.text} {turn.text}")
        else:
            out.append(turn)
    return out


def markdown(header: list[str], said: list[Said]) -> str:
    lines = [f"[{s.start.astimezone():%H:%M:%S}] {s.person}: {s.text}" for s in said]
    return "\n".join([*header, "", *lines, ""])


def as_json(said: list[Said]) -> str:
    rows = [
        {
            "person": s.person,
            "start": s.start.isoformat(),
            "text": s.text,
            "language": s.language,
        }
        for s in said
    ]
    return json.dumps(rows, ensure_ascii=False, indent=2)
