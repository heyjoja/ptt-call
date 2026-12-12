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
