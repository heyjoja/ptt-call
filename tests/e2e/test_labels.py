"""E2E: a raised hand is only an icon, and "waiting" is written whole and goes away when the wait ends (ADR 0036)."""

from typing import Any

import pytest
from playwright.sync_api import Browser, Playwright

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
FONT = "getComputedStyle(document.getElementById('ptt')).fontSize"
CLIPPED = "(() => { const b = document.getElementById('ptt'); return b.scrollWidth > b.clientWidth + 1; })()"


def learn(client: Client) -> None:
    """The first press, so the button's instructions are gone."""
    client.press()
    client.until(lambda v: v["holder"] == "you")
    client.release()
    client.page.wait_for_function(
        "document.getElementById('ptt').classList.contains('icon-only')"
    )


def wait_in_queue(
    browser: Browser, base_url: str, options: dict[str, Any] | None = None
) -> tuple[Client, Client]:
    """ana holds the floor; bob has already learned the button and now waits behind her."""
    ana = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "ana")
    code = ana.join(base_url)
    bob = Client(
        browser.new_context(
            **(options or {"viewport": {"width": 1100, "height": 700}})
        ),
        "bob",
    )
    bob.join(base_url, code)
    learn(bob)
    ana.press()
    bob.until(lambda v: v["holder"] == "ana")
    bob.request()
    return ana, bob


def test_waiting_is_written_in_full_and_when_the_wait_ends_only_the_icon_is_left(
    browser: Browser, base_url: str
) -> None:
    ana, bob = wait_in_queue(browser, base_url)
    view = bob.until(lambda v: v["ptt"] == "Waiting…")
    assert (
        view["ptt"] == "Waiting…"
    )  # not "Waiting for the queue": the whole word, short enough never to be cut
    assert (
        bob.page.get_attribute("#ptt", "title") == "Waiting for the queue"
    )  # the long version is one hover away
    assert bob.page.evaluate(FONT) != "0px" and not bob.page.evaluate(CLIPPED)
    bob.request()  # leaves the queue: the wait is over
    bob.page.wait_for_function(
        "document.getElementById('ptt').classList.contains('icon-only')"
    )
    assert bob.page.evaluate(FONT) == "0px"  # only the icon is left
    ana.context.close()
    bob.context.close()


def test_the_spanish_word_is_whole_on_a_phone(
    browser: Browser, pw: Playwright, base_url: str
) -> None:
    ana, bob = wait_in_queue(
        browser, base_url, {**pw.devices["iPhone 13"], "locale": "es-MX"}
    )
    view = bob.until(lambda v: v["ptt"] == "Esperando…")
    assert view["ptt"] == "Esperando…" and not bob.page.evaluate(CLIPPED)
    assert bob.page.get_attribute("#ptt", "title") == "Esperando en la cola"
    ana.context.close()
    bob.context.close()


def test_a_raised_hand_in_the_open_conversation_is_only_an_icon_on_the_tile(
    duo: tuple[Client, Client],
) -> None:
    ana, bob = duo
    ana.page.check("#duplex-switch")
    bob.page.wait_for_function("document.body.dataset.duplex === 'true'")
    bob.request()
    state = ana.page.locator(".tile:has(.pill:text-is('bob')) .state")
    state.wait_for()
    assert (
        state.inner_text() == "" and state.locator("svg").count() == 1
    )  # no word, a hand
    assert (
        state.get_attribute("aria-label") == "hand raised"
        and state.get_attribute("title") == "hand raised"
    )
    assert (
        "(hand raised)" in ana.view()["members"][1]
    )  # screen readers still get the words


def test_waiting_for_the_floor_in_push_to_talk_shows_the_hand_too(
    duo: tuple[Client, Client],
) -> None:
    ana, bob = duo
    ana.press()
    bob.until(lambda v: v["holder"] == "ana")
    bob.request()
    state = ana.page.locator(".tile:has(.pill:text-is('bob')) .state")
    state.wait_for()
    assert state.inner_text() == "" and state.locator("svg").count() == 1
    assert state.get_attribute("aria-label") == "waiting"


def test_the_words_still_show_for_the_states_that_are_not_a_raised_hand(
    duo: tuple[Client, Client],
) -> None:
    ana, bob = duo
    ana.press()
    bob.until(lambda v: v["holder"] == "ana")
    speaking = bob.page.locator(".tile:has(.pill:text-is('ana')) .state")
    speaking.wait_for()
    assert speaking.inner_text() == "speaking"


def test_the_hand_icon_follows_the_language(browser: Browser, base_url: str) -> None:
    ana = Client(
        browser.new_context(viewport={"width": 1100, "height": 700}, locale="es-ES"),
        "ana",
    )
    code = ana.join(base_url)
    bob = Client(
        browser.new_context(viewport={"width": 1100, "height": 700}, locale="es-ES"),
        "bob",
    )
    bob.join(base_url, code)
    ana.page.check("#duplex-switch")
    bob.page.wait_for_function("document.body.dataset.duplex === 'true'")
    bob.request()
    state = ana.page.locator(".tile:has(.pill:text-is('bob')) .state")
    state.wait_for()
    assert state.get_attribute("aria-label") == "mano levantada"
    ana.context.close()
    bob.context.close()


def test_taking_the_turn_is_only_a_yellow_hand_because_the_button_already_says_it(
    browser: Browser, base_url: str
) -> None:
    ana = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "ana")
    code = ana.join(base_url)
    bob = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "bob")
    bob.join(base_url, code)
    ana.press()
    bob.until(lambda v: v["holder"] == "ana")
    bob.request()  # waits behind ana...
    ana.release()  # ...and is now called: his turn is pending
    state = ana.page.locator(".tile:has(.pill:text-is('bob')) .state")
    ana.page.wait_for_function("document.querySelector('.tile.pending') !== null")
    assert (
        state.inner_text() == "" and state.locator("svg").count() == 1
    )  # no words on the tile
    assert (
        state.get_attribute("aria-label") == "taking the turn"
    )  # still there for a screen reader
    assert (
        state.evaluate("(el) => getComputedStyle(el).color") == "rgb(245, 166, 35)"
    )  # the hand is yellow
    assert (
        bob.until(lambda v: "Your turn" in v["ptt"])["ptt"] == "Your turn: hold to talk"
    )  # the button says it
    ana.context.close()
    bob.context.close()


def test_the_main_moderator_is_a_golden_star_and_the_others_an_outlined_star_with_no_words(
    duo: tuple[Client, Client],
) -> None:
    ana, bob = duo
    ana.act("appoint", "bob")
    bob.until(lambda v: v["panel"])
    main = bob.page.locator(".tile:has(.pill:text-is('ana')) .badge")
    other = ana.page.locator(".tile:has(.pill:text-is('bob')) .badge")
    main.wait_for()
    other.wait_for()
    assert (
        main.inner_text() == "" and main.locator("svg").count() == 1
    )  # no words, a star
    assert (
        main.get_attribute("aria-label") == "main moderator"
        and main.get_attribute("title") == "main moderator"
    )
    assert (
        main.locator("svg").evaluate("(el) => getComputedStyle(el).fill")
        == "rgb(245, 179, 1)"
    )  # golden, filled
    assert other.inner_text() == "" and other.locator("svg").count() == 1
    assert other.get_attribute("aria-label") == "moderator"
    assert (
        other.locator("svg").evaluate("(el) => getComputedStyle(el).fill") == "none"
    )  # an outline, like the hand
    hand_style = "(el) => { const s = getComputedStyle(el); return [s.backgroundColor, s.borderRadius, s.display]; }"
    ana.page.keyboard.press("Escape")
    assert other.evaluate(hand_style)[0] == "rgb(255, 255, 255)" and other.evaluate(
        hand_style
    )[2] in ("flex", "inline-flex")  # the same small white pill as the hand
    assert (
        "(main moderator)" in bob.view()["members"][0]
        or "(main moderator)" in ana.view()["members"][0]
    )  # screen readers keep the words


def test_the_role_stars_speak_the_language_of_the_person(
    browser: Browser, base_url: str
) -> None:
    ana = Client(
        browser.new_context(viewport={"width": 1100, "height": 700}, locale="es-ES"),
        "ana",
    )
    ana.join(base_url)
    badge = ana.page.locator(".tile .badge")
    badge.wait_for()
    assert (
        badge.get_attribute("aria-label") == "moderador principal"
        and badge.inner_text() == ""
    )
    ana.context.close()
