"""E2E: the meeting creator is the main moderator; joiners are participants (ADR 0010)."""

import pytest

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]


def test_creator_is_shown_as_main_moderator_to_everyone(duo: Duo) -> None:
    ana, bob = duo
    mine = ana.until(lambda v: any("main moderator" in m for m in v["members"]))
    theirs = bob.until(lambda v: any("main moderator" in m for m in v["members"]))
    assert "you (main moderator)" in mine["members"]
    assert "ana (main moderator)" in theirs["members"]


def test_a_joiner_is_a_plain_participant(duo: Duo) -> None:
    _, bob = duo
    members = bob.until(lambda v: len(v["members"]) == 2)["members"]
    assert [m for m in members if m.startswith("you")] == ["you"]


def test_unknown_meeting_code_is_reported(duo: Duo, base_url: str) -> None:
    ana, _ = duo
    stranger = Client(ana.context.browser.new_context(), "zed")  # type: ignore[union-attr]
    stranger.join(base_url, "nonexistent")
    status = stranger.until(lambda v: "not found" in v["status"])["status"]
    stranger.context.close()
    assert "not found" in status
