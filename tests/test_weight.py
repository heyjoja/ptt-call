"""What a slow link pays for: the page's images and how the call asks for video (ADR 0128)."""

from pathlib import Path

STATIC = Path(__file__).parent.parent / "src" / "ptt_call" / "static"
AUDIO = STATIC / "audio.js"


def test_the_logo_is_sized_for_the_places_it_is_shown() -> None:
    assert (STATIC / "logo.webp").stat().st_size <= 20_000  # shown at most 52 CSS px


def test_no_picture_in_the_page_is_heavier_than_a_hundred_kilobytes() -> None:
    heavy = [
        p.name
        for p in STATIC.glob("*.*")
        if p.suffix in {".png", ".jpg", ".webp"} and p.stat().st_size > 100_000
    ]
    assert heavy == []


def test_video_only_shrinks_to_the_tile_on_a_slow_link() -> None:
    text = AUDIO.read_text()
    assert (
        "adaptiveStream: slowLink()" in text
    )  # on a good link everybody gets the best layer
    assert "adaptiveStream: true" not in text
    assert (
        "dynacast: true" in text
    )  # stops layers nobody watches: costs nobody any quality


def test_one_place_decides_what_a_slow_link_is() -> None:
    link = (STATIC / "link.js").read_text()
    assert "effectiveType" in link and "saveData" in link
    assert (
        "effectiveType" not in (STATIC / "preload.js").read_text()
    )  # it asks, it does not decide
