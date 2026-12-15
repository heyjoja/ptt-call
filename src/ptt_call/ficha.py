"""The call's fact sheet, the first page of notes.pdf (ADR 0087): what it was, when, for how long and who was in it."""

from datetime import datetime
from typing import NamedTuple

from ptt_call.pdf_doc import Line
from ptt_call.store_types import About, Person

ROLES = {
    "main": "moderador principal",
    "moderator": "moderador",
}  # shortcut: Spanish only; a language setting if needed


class CallFacts(NamedTuple):
    code: str
    about: About
    start: datetime
    seconds: float
    people: tuple[Person, ...]


def length(seconds: float) -> str:
    """'1 h 05 min', '12 min' or '40 s'."""
    total = int(seconds)
    hours, minutes = divmod(total // 60, 60)
    if hours:
        return f"{hours} h {minutes:02d} min"
    return f"{minutes} min" if minutes else f"{total} s"


def _who(person: Person) -> str:
    role = ROLES.get(person.role)
    return f"•  {person.user}" + (f" ({role})" if role else "")


def header(facts: CallFacts) -> list[str]:
    """The top of transcript.md: what the call was, when, how long and who came."""
    names = ", ".join(p.user for p in facts.people) or "-"
    return [
        f"# Transcripción — {facts.about.title or facts.code}",
        f"Fecha: {facts.start:%d/%m/%Y %H:%M} · Duración: {length(facts.seconds)}",
        f"Participantes: {names}",
    ]


def ficha(facts: CallFacts) -> list[Line]:
    rows = [Line("Ficha de la llamada", 20, True), Line("", 6)]
    if facts.about.title:
        rows.append(Line(f"Título: {facts.about.title}"))
    rows += [
        Line(f"Código: {facts.code}"),
        Line(f"Fecha: {facts.start:%d/%m/%Y %H:%M}"),
        Line(f"Duración: {length(facts.seconds)}"),
        Line("", 6),
        Line(f"Participantes ({len(facts.people)})", 12, True),
        *(Line(_who(p)) for p in facts.people),
    ]
    if facts.about.agenda:
        rows += [
            Line("", 6),
            Line("Agenda", 12, True),
            *(Line(f"•  {topic}") for topic in facts.about.agenda),
        ]
    return [*rows, Line("", 14), Line("Notas", 18, True), Line("", 6)]
