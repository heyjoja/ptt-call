"""Display names: real names in any language are fine, markup and tricks are not (ADR 0018)."""

import pytest

from ptt_call.protocol import clean_name, valid_name


@pytest.mark.parametrize(
    "name",
    [
        "ana",
        "Juan Pérez",
        "José",
        "María-José",
        "O'Brien",
        "李雷",
        "Ana 2",
        "Dr. Who",
        "Zoë",
        "x" * 32,
        "a",
    ],
)
def test_real_names_are_accepted(name: str) -> None:
    assert valid_name(name)


@pytest.mark.parametrize(
    "name",
    [
        "",
        " ",
        "x" * 33,
        "a<b>",
        "ana\n",
        "ana\u200bx",
        "-ana",
        ".ana",
        "a/b",
        "a&b",
        "a\u202eb",
        "ana\x00",
    ],
)
def test_empty_markup_control_and_overlong_names_are_refused(name: str) -> None:
    assert not valid_name(name)


def test_clean_name_trims_and_composes_accents() -> None:
    decomposed = "Jose\u0301"  # e + combining acute, as some keyboards produce it
    assert clean_name("  Juan Pérez \t") == "Juan Pérez"
    assert clean_name(decomposed) == "José" and valid_name(clean_name(decomposed))
