"""E2E: moderation controls on the page (ADR 0010, slice 4)."""

import pytest

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]
Trio = tuple[Client, Client, Client]


def test_only_moderators_see_the_panel_and_the_actions(duo: Duo) -> None:
    ana, bob = duo
    mine, theirs = ana.view(), bob.view()
    assert mine["panel"] and "cut:" in mine["actions"]
    assert not theirs["panel"] and theirs["actions"] == []


def test_main_appoints_and_revokes_a_moderator(duo: Duo) -> None:
    ana, bob = duo
    ana.act("appoint", "bob")
    assert bob.until(lambda v: v["panel"])["panel"]
    assert (
        "bob (moderator)"
        in ana.until(lambda v: "bob (moderator)" in v["members"])["members"]
    )
    ana.act("revoke", "bob")
    assert not bob.until(lambda v: not v["panel"])["panel"]


def test_a_moderator_cuts_the_speaker(trio: Trio) -> None:
    ana, _, cy = trio
    cy.press()
    ana.until(lambda v: v["holder"] == "cy")
    ana.act("cut")
    assert "took the floor away" in cy.until(lambda v: "took" in v["status"])["status"]
    assert ana.until(lambda v: v["holder"] == "nobody")["holder"] == "nobody"


def test_give_puts_someone_first_in_the_queue(trio: Trio) -> None:
    ana, bob, cy = trio
    cy.press()
    ana.until(lambda v: v["holder"] == "cy")
    bob.request()
    ana.until(lambda v: v["queueItems"] == ["bob"])
    ana.act("give", "ana")
    assert ana.until(lambda v: v["queueItems"] == ["you", "bob"])["queueItems"] == [
        "you",
        "bob",
    ]


def test_reorder_and_remove_people_in_the_queue(trio: Trio) -> None:
    ana, bob, cy = trio
    cy.press()
    ana.until(lambda v: v["holder"] == "cy")
    bob.request()
    ana.until(lambda v: v["queueItems"] == ["bob"])
    ana.request()
    ana.until(lambda v: v["queueItems"] == ["bob", "you"])
    ana.act("move", "bob", index="1")
    ana.until(lambda v: v["queueItems"] == ["you", "bob"])
    ana.act("remove", "bob")
    assert ana.until(lambda v: v["queueItems"] == ["you"])["queueItems"] == ["you"]


def test_limits_are_changed_and_shown_to_everyone(duo: Duo) -> None:
    ana, bob = duo
    ana.set_limits(30, 5)
    shown = bob.until(lambda v: "30 s" in v["limitsInfo"])["limitsInfo"]
    assert shown == "Turn limit 30 s · claim window 5 s"
    bob.press()
    timer = bob.until(lambda v: v["timer"] != "")["timer"]
    assert 28 <= int(timer.split("s")[0]) <= 30  # the new turn limit applies
