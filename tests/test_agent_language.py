"""Aimee answers in the language of the command, with a voice and an accent that fit it (ADR 0067)."""

import importlib.util
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[1] / "agent" / "src" / "language.py"
spec = importlib.util.spec_from_file_location("agent_language", SOURCE)
assert spec and spec.loader
language = importlib.util.module_from_spec(spec)
spec.loader.exec_module(language)


@pytest.mark.parametrize(
    "command",
    [
        "saluda",
        "dime la hora",
        "¿qué tal el equipo?",
        "resume la reunión",
        "hola a todos",
        "gracias",
    ],
)
def test_spanish_commands_get_spanish(command: str) -> None:
    assert language.spoken(command) == "es"


@pytest.mark.parametrize(
    "command",
    [
        "say hello",
        "what time is it",
        "summarize the meeting please",
        "thanks",
        "tell everyone hi",
    ],
)
def test_english_commands_get_english(command: str) -> None:
    assert language.spoken(command) == "en"


def test_what_cannot_be_told_apart_is_spanish_the_main_language_of_the_team() -> None:
    assert language.spoken("Aimee") == "es" and language.spoken("") == "es"


def test_every_language_has_its_own_voice_and_instruction() -> None:
    for code in ("es", "en"):
        assert language.VOICES[code] and language.ANSWER_IN[code]
