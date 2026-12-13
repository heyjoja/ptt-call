"""E2E: the End meeting button (main moderator only) and its confirmation (ADR 0014)."""

import pytest

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]


def test_only_the_main_moderator_sees_the_end_button(duo: Duo) -> None:
    ana, bob = duo
    assert "end:" in ana.view()["actions"]
    ana.act("appoint", "bob")
    bob.until(lambda v: v["panel"])
    assert "end:" not in bob.view()["actions"]  # an appointed moderator cannot end it


def test_ending_the_meeting_disconnects_everyone_and_kills_the_link(
    duo: Duo, guest: Client, base_url: str
) -> None:
    ana, bob = duo
    ana.page.on("dialog", lambda dialog: dialog.accept())
    ana.act("end")
    for client in (ana, bob):
        assert "ended" in client.until(lambda v: "ended" in v["status"])["status"]
    guest.page.goto(f"{base_url}/m/{ana.code}")
    guest.page.fill("#user", "cy")
    guest.page.click("#join button")
    assert "not found" in guest.until(lambda v: "not found" in v["status"])["status"]


def test_declining_the_confirmation_keeps_the_meeting(duo: Duo) -> None:
    ana, bob = duo
    ana.page.on("dialog", lambda dialog: dialog.dismiss())
    ana.act("end")
    ana.page.wait_for_timeout(1500)
    assert bob.view()["count"] == "2" and "ended" not in bob.view()["status"]


def test_the_exit_button_is_an_exit_icon_not_a_power_icon(duo: Duo) -> None:
    ana, _ = duo
    paths = ana.page.eval_on_selector_all(
        "#end-meeting svg path", "(ps) => ps.map((p) => p.getAttribute('d'))"
    )
    assert (
        "M16 17l5-5-5-5" in paths and "M12 2v10" not in paths
    )  # an arrow leaving a door, not the power symbol


def test_the_exit_button_goes_away_when_the_meeting_is_over_and_returns_for_the_next_one(
    duo: Duo, base_url: str
) -> None:
    ana, _ = duo
    ana.page.on("dialog", lambda dialog: dialog.accept())
    assert ana.page.is_visible("#end-meeting")
    ana.act("end")
    ana.page.wait_for_function(
        "document.body.dataset.view === 'lobby'"
    )  # the meeting ended: she is out
    assert not ana.page.is_visible("#end-meeting") and ana.page.evaluate(
        "document.getElementById('end-meeting').hidden"
    )
    ana.page.click(
        "#create"
    )  # and a new meeting gives it back to its creator (the rules form is still open)
    ana.page.wait_for_function("document.body.dataset.view === 'live'")
    assert ana.page.is_visible("#end-meeting")
