"""E2E: whoever is talking has a pulsing avatar for everybody, and showing it costs no bandwidth (ADR 0037).

The pulse follows the audio this device actually receives (or sends), measured on the device itself: Chrome's fake
microphone is a beep twice a second, which is what keeps these tests honest about "audio is arriving".
"""

import json
from typing import Any

import pytest
from playwright.sync_api import Browser, Page

from tests.e2e.audio_helpers import connected
from tests.e2e.helpers import Client

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("needs_livekit")]
PULSING = "(u) => [...document.querySelectorAll(`.avatar[data-user=\"${u}\"]`)].some((e) => e.classList.contains('speaking-now'))"


def person(browser: Browser, name: str, **options: Any) -> Client:
    return Client(
        browser.new_context(viewport={"width": 1100, "height": 700}, **options), name
    )


def pulsing(page: Page, user: str) -> bool:
    return bool(page.evaluate(PULSING, user))


def trio_in_a_call(browser: Browser, base_url: str) -> tuple[Client, Client, Client]:
    ana, bob, cy = person(browser, "ana"), person(browser, "bob"), person(browser, "cy")
    code = ana.join(base_url)
    bob.join(base_url, code)
    cy.join(base_url, code)
    connected(ana, bob, cy)
    return ana, bob, cy


def test_the_avatar_of_whoever_is_talking_pulses_for_everyone_and_stops_when_the_audio_stops(
    browser: Browser, base_url: str
) -> None:
    ana, bob, cy = trio_in_a_call(browser, base_url)
    assert not pulsing(bob.page, "ana")  # nobody has said anything yet
    ana.press()
    for listener in (bob, cy):
        listener.page.wait_for_function(PULSING, arg="ana", timeout=15000)
    assert bob.page.evaluate(
        "document.getElementById('stage-avatar').classList.contains('speaking-now')"
    )  # on the stage...
    assert bob.page.evaluate(
        "document.querySelector('.tile .avatar[data-user=\"ana\"]').classList.contains('speaking-now')"
    )  # ...and her tile
    ana.page.wait_for_function(
        PULSING, arg="ana", timeout=15000
    )  # she sees her own avatar pulse too
    assert not pulsing(bob.page, "bob")  # only the one who talks
    ana.release()
    bob.page.wait_for_function(
        "(u) => ![...document.querySelectorAll(`.avatar[data-user=\"${u}\"]`)].some((e) => e.classList.contains('speaking-now'))",
        arg="ana",
        timeout=12000,
    )
    for client in (ana, bob, cy):
        client.context.close()


def test_nobody_pulses_in_a_quiet_call(browser: Browser, base_url: str) -> None:
    ana, bob, cy = trio_in_a_call(browser, base_url)
    for client in (ana, bob, cy):
        client.page.wait_for_timeout(3000)
        assert (
            client.page.evaluate("document.querySelectorAll('.speaking-now').length")
            == 0
        )
        client.context.close()


def test_in_the_open_conversation_everybody_who_talks_pulses_at_the_same_time(
    browser: Browser, base_url: str
) -> None:
    ana, bob, cy = trio_in_a_call(browser, base_url)
    ana.page.check("#duplex-switch")
    for client in (ana, bob, cy):
        client.page.wait_for_function("document.body.dataset.duplex === 'true'")
    ana.page.click("#ptt")
    bob.page.click("#ptt")
    for user in ("ana", "bob"):
        cy.page.wait_for_function(PULSING, arg=user, timeout=20000)
    assert not pulsing(cy.page, "cy")  # cy only listens
    for client in (ana, bob, cy):
        client.context.close()


def test_the_pulse_is_in_the_colour_of_the_avatar_and_stays_visible_without_motion(
    browser: Browser, base_url: str
) -> None:
    ana = person(browser, "ana")
    bob = person(browser, "bob", reduced_motion="reduce")  # animations are off for him
    code = ana.join(base_url)
    bob.join(base_url, code)
    connected(ana, bob)
    ana.press()
    bob.page.wait_for_function(PULSING, arg="ana", timeout=15000)
    avatar = ana.page.locator('.tile .avatar[data-user="ana"]')
    avatar.wait_for()
    ana.page.wait_for_function(PULSING, arg="ana", timeout=15000)
    assert avatar.evaluate("(el) => getComputedStyle(el).animationName") == "voice"
    ring = bob.page.locator('.tile .avatar[data-user="ana"]').evaluate(
        "(el) => getComputedStyle(el).boxShadow"
    )
    assert (
        ring != "none"
    )  # without animation a steady ring in the same colour shows who is talking
    hue = bob.page.locator('.tile .avatar[data-user="ana"]').evaluate(
        "(el) => getComputedStyle(el).getPropertyValue('--hue').trim()"
    )
    assert hue.isdigit()  # the colour is the one the avatar was given by its name
    ana.release()
    ana.context.close()
    bob.context.close()


def test_showing_who_talks_adds_no_messages_to_the_call(
    browser: Browser, base_url: str
) -> None:
    """The indicator is worked out on the device from audio that is already arriving: nothing new is sent or received."""
    seen: dict[str, list[str]] = {"sent": [], "got": []}

    def hook(ws: Any) -> None:
        if "/ws/" not in ws.url:
            return
        ws.on(
            "framesent",
            lambda f: seen["sent"].append(json.loads(str(f)).get("type", "?")),
        )
        ws.on(
            "framereceived",
            lambda f: seen["got"].append(json.loads(str(f)).get("type", "?")),
        )

    ana, bob = person(browser, "ana"), person(browser, "bob")
    bob.page.on("websocket", hook)
    code = ana.join(base_url)
    bob.join(base_url, code)
    connected(ana, bob)
    bob.page.wait_for_timeout(1500)
    seen["sent"].clear()
    seen["got"].clear()
    ana.press()
    bob.page.wait_for_function(PULSING, arg="ana", timeout=15000)
    bob.page.wait_for_timeout(6000)  # six more seconds of a pulsing avatar
    ana.release()
    bob.page.wait_for_timeout(1500)
    assert set(seen["got"]) <= {"granted", "released", "pong", "signal"}, seen[
        "got"
    ]  # the usual news of a turn, nothing about "speaking"
    assert set(seen["sent"]) <= {"ping", "sig"}, seen[
        "sent"
    ]  # the listener says nothing new
    assert len(seen["got"]) <= 8, seen["got"]
    ana.context.close()
    bob.context.close()
