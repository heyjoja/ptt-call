"""E2E: the rules are chosen when the meeting is created, and everybody sees them (ADR 0021)."""

import pytest

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
SUMMARY = "Turn limit 30 s · claim window 5 s"


def test_the_creation_form_always_starts_at_60_and_7_seconds(
    guest: Client, base_url: str
) -> None:
    guest.page.goto(base_url)
    guest.page.click("#create-open")
    assert (
        guest.page.input_value("#new-turn"),
        guest.page.input_value("#new-claim"),
    ) == ("60", "7")


def test_the_rules_chosen_in_the_form_apply_and_are_listed_in_plain_words(
    guest: Client, base_url: str
) -> None:
    guest.page.goto(base_url)
    guest.page.fill("#user", "Luz")
    guest.page.click("#create-open")
    guest.page.fill("#new-turn", "30")
    guest.page.fill("#new-claim", "5")
    guest.page.click("#create")
    assert (
        guest.until(lambda v: v["limitsInfo"] == SUMMARY, timeout=15)["limitsInfo"]
        == SUMMARY
    )
    rules = guest.page.inner_text("#rules-list")
    assert "30 s" in rules and "5 s" in rules and "one person" in rules.lower()


def test_a_visitor_reads_the_rules_the_creator_chose(
    guest: Client, base_url: str
) -> None:
    made = guest.page.request.post(
        f"{base_url}/meetings", data={"turn_limit": 30, "claim_limit": 5}
    )
    guest.join(base_url, made.json()["code"])
    assert (
        guest.until(lambda v: v["limitsInfo"] == SUMMARY, timeout=15)["limitsInfo"]
        == SUMMARY
    )


def test_a_silly_rule_is_flagged_and_no_meeting_is_created(
    guest: Client, base_url: str
) -> None:
    posts: list[str] = []
    guest.page.on(
        "request", lambda r: posts.append(r.url) if r.method == "POST" else None
    )
    guest.page.goto(base_url)
    guest.page.fill("#user", "Luz")
    guest.page.click("#create-open")
    guest.page.fill("#new-turn", "1")
    guest.page.click("#create")
    guest.page.wait_for_timeout(500)
    assert (
        guest.page.evaluate("document.getElementById('new-turn').validity.valid")
        is False
    )
    assert guest.view()["view"] == "lobby" and posts == []


def test_moderators_have_no_rule_editor_inside_the_meeting(
    duo: tuple[Client, Client],
) -> None:
    ana, _ = duo
    assert (
        ana.page.locator("#limits").count() == 0
    )  # the rules are not for changing mid-call
    assert "cut:" in ana.view()["actions"]  # but taking the floor away is still there
