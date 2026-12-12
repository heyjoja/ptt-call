"""E2E: the lobby offers Join and Create; Create opens the rules form, then starts the meeting (ADR 0020, 0021)."""

import re

import pytest

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e


def test_the_lobby_starts_with_join_and_create_and_the_rules_wait_for_create(
    guest: Client, base_url: str
) -> None:
    guest.page.goto(base_url)
    assert guest.page.is_visible("#join") and guest.page.is_visible("#create-open")
    assert not guest.page.is_visible("#new-turn") and not guest.page.is_visible(
        "#create"
    )
    guest.page.click("#create-open")
    assert guest.page.is_visible("#new-turn") and guest.page.is_visible("#create")
    assert not guest.page.is_visible("#join")  # one thing at a time
    guest.page.click("#create-back")
    assert guest.page.is_visible("#join") and not guest.page.is_visible("#new-turn")


def test_create_a_meeting_makes_one_and_walks_you_in_as_its_moderator(
    guest: Client, base_url: str
) -> None:
    guest.page.goto(base_url)
    guest.page.fill("#user", "Luz")
    guest.page.click("#create-open")
    guest.page.click("#create")
    view = guest.until(lambda v: v["view"] == "live", timeout=15)
    assert view["view"] == "live" and re.search(
        r"/m/[\w-]+$", guest.page.url
    )  # in, and the link is ready
    assert guest.until(lambda v: "you (main moderator)" in v["members"])["count"] == "1"


def test_create_without_a_name_asks_for_it_and_creates_nothing(
    guest: Client, base_url: str
) -> None:
    posts: list[str] = []
    guest.page.on(
        "request", lambda r: posts.append(r.url) if r.method == "POST" else None
    )
    guest.page.goto(base_url)
    guest.page.click("#create-open")
    guest.page.click("#create")
    view = guest.until(lambda v: "name" in v["status"].lower())
    assert (
        view["view"] == "lobby"
        and guest.page.evaluate("document.activeElement.id") == "user"
    )
    assert posts == []  # no meeting is made for a nameless visitor


def test_a_failed_creation_says_so_instead_of_doing_nothing(
    guest: Client, base_url: str
) -> None:
    guest.page.route("**/meetings", lambda route: route.fulfill(status=500))
    guest.page.goto(base_url)
    guest.page.fill("#user", "Luz")
    guest.page.click("#create-open")
    guest.page.click("#create")
    view = guest.until(lambda v: "could not create" in v["status"].lower())
    assert view["view"] == "lobby"
    guest.errors.clear()  # Chrome itself logs the 500 we injected on purpose
