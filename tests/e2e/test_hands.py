"""E2E: in open-microphone mode the raised hand only lines you up; it never gives the floor (ADR 0028)."""

import pytest

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]
OPEN = "document.body.dataset.duplex === 'true'"
CLOSED = "document.body.dataset.duplex === 'false'"


def label(client: Client) -> str | None:
    name: str | None = client.view()["queueBtn"]
    return name


def open_mode(ana: Client, bob: Client) -> None:
    ana.page.check("#duplex-switch")
    for client in (ana, bob):
        client.page.wait_for_function(OPEN)


def test_the_hand_button_changes_its_meaning_when_the_mode_opens(duo: Duo) -> None:
    ana, bob = duo
    assert label(bob) == "Request the floor"
    open_mode(ana, bob)
    assert label(bob) == "Raise your hand"
    assert ana.page.inner_text(".tab-queue h2") == "Raised hands"


def test_a_raised_hand_lines_you_up_without_giving_you_the_floor(duo: Duo) -> None:
    ana, bob = duo
    open_mode(ana, bob)
    bob.request()
    assert (
        bob.until(lambda v: v["queueBtn"] == "Lower your hand")["queueBtn"]
        == "Lower your hand"
    )
    assert ana.until(lambda v: v["queueItems"] == ["bob"])["queueItems"] == ["bob"]
    view = bob.view()
    assert view["holder"] == "nobody" and "Your turn" not in view["status"]
    assert view["ptt"] == "Talk"  # nothing was granted and nothing was taken away
    assert ana.view()["queueItems"] == [
        "bob"
    ]  # and it stays listed: no claim window runs out


def test_tapping_the_hand_again_lowers_it(duo: Duo) -> None:
    ana, bob = duo
    open_mode(ana, bob)
    bob.request()
    bob.until(lambda v: v["queueBtn"] == "Lower your hand")
    bob.request()
    assert (
        bob.until(lambda v: v["queueBtn"] == "Raise your hand")["queueBtn"]
        == "Raise your hand"
    )
    assert ana.until(lambda v: v["queueItems"] == [])["queueItems"] == []


def test_a_moderator_can_lower_a_hand_but_not_give_the_floor(duo: Duo) -> None:
    ana, bob = duo
    open_mode(ana, bob)
    bob.request()
    view = ana.until(lambda v: v["queueItems"] == ["bob"])
    assert not any(
        a.startswith("give:") for a in view["actions"]
    )  # there is no floor to give
    ana.act("remove", "bob")
    assert (
        bob.until(lambda v: v["queueBtn"] == "Raise your hand")["queueBtn"]
        == "Raise your hand"
    )


def test_closing_the_mode_brings_back_the_floor_queue_as_it_was(duo: Duo) -> None:
    ana, bob = duo
    open_mode(ana, bob)
    bob.request()
    bob.until(lambda v: v["queueBtn"] == "Lower your hand")
    ana.page.uncheck("#duplex-switch")
    bob.page.wait_for_function(CLOSED)
    assert label(bob) == "Request the floor"
    assert (
        ana.until(lambda v: v["queueItems"] == [])["queueItems"] == []
    )  # the hands went down with the mode
    ana.press()
    bob.until(lambda v: v["holder"] == "ana")
    bob.request()  # the real queue: bob waits for his turn
    assert (
        bob.until(lambda v: v["queueBtn"] == "Leave the queue")["queueBtn"]
        == "Leave the queue"
    )
    assert ana.until(lambda v: v["queueItems"] == ["bob"])["queueItems"] == ["bob"]
