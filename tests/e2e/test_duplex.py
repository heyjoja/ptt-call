"""E2E: the open-microphone switch: everyone may talk at once, no floor (ADR 0028)."""

import pytest

from tests.e2e.audio_helpers import connected, force_publish
from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]
Trio = tuple[Client, Client, Client]
OPEN = "document.body.dataset.duplex === 'true'"
CLOSED = "document.body.dataset.duplex === 'false'"
CLOSED_NOW = "() => " + CLOSED


def open_for_all(ana: Client, *others: Client) -> None:
    ana.page.check("#duplex-switch")
    for page in (ana, *others):
        page.page.wait_for_function(OPEN)


def test_it_starts_off_and_looks_like_a_switch(duo: Duo) -> None:
    ana, bob = duo
    assert ana.page.get_attribute("#duplex-switch", "role") == "switch"
    assert not ana.page.is_checked("#duplex-switch")
    assert bob.page.evaluate(CLOSED_NOW) and bob.view()["ptt"].startswith(
        "Hold to talk"
    )


def test_only_moderators_see_the_switch(duo: Duo) -> None:
    ana, bob = duo
    assert ana.page.is_visible("#duplex-switch") and not bob.page.is_visible(
        "#duplex-switch"
    )


def test_opening_it_changes_every_page(duo: Duo) -> None:
    ana, bob = duo
    open_for_all(ana, bob)
    assert bob.page.is_visible(
        "#queue"
    )  # the hand stays: it now only says "I want to speak"
    assert bob.view()["ptt"] == "Talk"
    assert bob.view()["stageTitle"] == "Open conversation"


def test_the_talk_button_becomes_a_microphone_switch(duo: Duo) -> None:
    ana, bob = duo
    open_for_all(ana, bob)
    bob.page.click("#ptt")
    assert bob.until(lambda v: v["ptt"].startswith("Talking"))["ptt"].startswith(
        "Talking"
    )
    bob.page.click("#ptt")  # a tap, not a hold: it stays open until tapped again
    assert bob.until(lambda v: v["ptt"] == "Talk")["ptt"] == "Talk"


def test_the_space_bar_toggles_the_microphone_too(duo: Duo) -> None:
    ana, bob = duo
    open_for_all(ana, bob)
    ana.page.keyboard.press("Space")
    assert ana.until(lambda v: v["ptt"].startswith("Talking"))["ptt"].startswith(
        "Talking"
    )


def test_opening_it_takes_the_floor_from_the_speaker(duo: Duo) -> None:
    ana, bob = duo
    bob.press()
    ana.until(lambda v: v["holder"] == "bob")
    open_for_all(ana, bob)
    assert ana.until(lambda v: v["holder"] != "bob")["holder"] != "bob"


def test_closing_it_brings_back_push_to_talk(duo: Duo) -> None:
    ana, bob = duo
    open_for_all(ana, bob)
    bob.page.click("#ptt")
    ana.page.uncheck("#duplex-switch")
    bob.page.wait_for_function(CLOSED)
    assert bob.page.is_visible("#queue") and bob.view()["ptt"].startswith(
        "Hold to talk"
    )
    bob.press()
    assert bob.until(lambda v: v["holder"] == "you")["holder"] == "you"


@pytest.mark.usefixtures("needs_livekit")
def test_everyone_is_heard_at_once_and_closing_it_silences_them(trio: Trio) -> None:
    ana, bob, cy = trio
    connected(ana, bob, cy)
    open_for_all(ana, bob, cy)
    ana.page.click("#ptt")
    bob.page.click("#ptt")
    heard = cy.until(lambda v: "ana" in v["audio"] and "bob" in v["audio"], timeout=20)[
        "audio"
    ]
    assert "ana" in heard and "bob" in heard  # two voices at the same time
    ana.page.uncheck("#duplex-switch")
    bob.page.wait_for_function(CLOSED)
    assert force_publish(bob).startswith("denied")  # the lock is back in LiveKit


def test_on_a_computer_the_button_mentions_the_space_bar(duo: Duo) -> None:
    ana, bob = duo
    open_for_all(ana, bob)
    assert (
        ana.view()["ptt"] == "Talk (or press Space)"
    )  # a phone has no keyboard: bob just sees Talk
    assert bob.view()["ptt"] == "Talk"


def test_a_switch_the_server_never_confirms_goes_back_off_and_says_so(
    duo: Duo,
) -> None:
    ana, _ = duo
    ana.page.evaluate(  # a server that does not know the message (an old process) never answers it
        """() => { const send = WebSocket.prototype.send;
        WebSocket.prototype.send = function (d) { return String(d).includes('duplex') ? undefined : send.call(this, d); }; }"""
    )
    ana.page.check("#duplex-switch")
    ana.page.wait_for_function(
        "!document.getElementById('duplex-switch').checked", timeout=5000
    )
    assert "could not" in ana.view()["status"].lower()
    assert ana.view()["ptt"].startswith("Hold to talk")
