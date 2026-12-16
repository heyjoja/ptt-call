"""The entering screen has more than a thousand different phrases in each language (ADR 0126)."""

import re
from pathlib import Path

import pytest

STATIC = Path(__file__).parent.parent / "src" / "ptt_call" / "static"
LINE = re.compile(r'^\s+"(.+)",$', re.MULTILINE)


def lists(language: str) -> tuple[list[str], list[str]]:
    text = (STATIC / f"phrases_{language}.js").read_text()
    templates, things = text.split("export const things")
    return LINE.findall(templates), LINE.findall(things)


@pytest.mark.parametrize("language", ["en", "es"])
def test_there_are_over_a_thousand_different_phrases(language: str) -> None:
    templates, things = lists(language)
    phrases = {t.replace("{x}", x) for t in templates for x in things}
    assert len(phrases) >= 1000 and len(phrases) == len(templates) * len(things)


@pytest.mark.parametrize("language", ["en", "es"])
def test_every_template_has_its_one_gap_and_nothing_repeats(language: str) -> None:
    templates, things = lists(language)
    assert all(t.count("{x}") == 1 for t in templates)
    assert len(set(templates)) == len(templates) and len(set(things)) == len(things)


def test_spanish_never_puts_a_or_de_before_the_thing() -> None:
    templates, _ = lists("es")
    assert not [
        t for t in templates if re.search(r"\b(a|de)\s+\{x\}", t)
    ]  # "a el" and "de el" do not exist
