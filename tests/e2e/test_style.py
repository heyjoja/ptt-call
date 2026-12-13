"""E2E: the meeting page layout and look (ADR 0020): lobby, stage, tiles, share link, small screens."""

import pytest
from playwright.sync_api import Browser

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]


def test_the_lobby_shows_until_you_join_and_the_meeting_replaces_it(
    duo: Duo, guest: Client, base_url: str
) -> None:
    ana, _ = duo
    guest.page.goto(base_url)
    assert guest.view()["view"] == "lobby" and guest.page.is_visible("#join")
    assert not guest.page.is_visible("#stage-live")
    guest.join(base_url, ana.code)
    view = guest.until(lambda v: v["view"] == "live")
    assert view["view"] == "live" and not guest.page.is_visible("#join")
    assert guest.page.is_visible("#stage-live")


def test_a_refusal_brings_the_lobby_back_so_you_can_fix_it(
    duo: Duo, guest: Client, base_url: str
) -> None:
    ana, _ = duo
    guest.page.goto(f"{base_url}/m/{ana.code}")
    guest.page.fill("#user", "<b>")
    guest.page.click("#join button")
    view = guest.until(lambda v: "invalid name" in v["status"], timeout=10)
    assert view["view"] == "lobby" and guest.page.is_visible(
        "#join"
    )  # the form is there to retry
    assert guest.page.is_visible("#status")  # and the reason is on screen, not hidden


def test_the_share_button_copies_the_meeting_link(duo: Duo, base_url: str) -> None:
    ana, _ = duo
    ana.context.grant_permissions(
        ["clipboard-read", "clipboard-write"], origin=base_url
    )
    ana.page.click("#share")
    ana.page.wait_for_function(
        "document.getElementById('share').textContent.includes('copied')"
    )
    assert ana.page.evaluate("navigator.clipboard.readText()") == ana.page.url


def test_participants_are_tiles_with_an_avatar_a_name_pill_and_a_role_badge(
    duo: Duo,
) -> None:
    _, bob = duo
    tile = bob.page.locator("#members li", has_text="ana").first
    assert tile.locator(".avatar").inner_text() == "A"
    assert tile.locator(".pill").inner_text() == "ana"
    assert (
        tile.locator(".badge").get_attribute("aria-label") == "main moderator"
    )  # a golden star: the words are for screen readers


def test_the_stage_says_who_has_the_floor(duo: Duo) -> None:
    ana, bob = duo
    assert (
        bob.until(lambda v: v["stageTitle"] == "The floor is free")["stageTitle"]
        == "The floor is free"
    )
    ana.press()
    assert (
        bob.until(lambda v: v["stageTitle"] == "ana is speaking")["stageTitle"]
        == "ana is speaking"
    )
    assert (
        ana.until(lambda v: v["stageTitle"] == "You have the floor")["stageTitle"]
        == "You have the floor"
    )


def test_nothing_overflows_sideways_on_a_phone_or_a_desktop(
    duo: Duo, browser: Browser
) -> None:
    for client in duo:  # ana is desktop-sized, bob is an iPhone-sized screen
        overflow = client.page.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth"
        )
        assert overflow <= 1, f"{client.name} scrolls sideways by {overflow}px"
