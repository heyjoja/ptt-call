"""E2E: the phone layout (ADR 0023): a floating talk bar, tabs for queue and rules, a compact header."""

import pytest

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]  # ana: desktop, bob: iPhone 13
BOX = "(s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }"


def test_the_talk_bar_floats_at_the_bottom_and_stays_put_when_the_page_scrolls(
    duo: Duo,
) -> None:
    _, bob = duo
    bob.page.wait_for_selector(
        "#ptt", state="visible"
    )  # the live view can still be switching in
    bob.page.evaluate("document.body.style.minHeight = '3000px'")  # force a long page
    before = bob.page.evaluate(BOX, "#ptt")
    bob.page.evaluate("window.scrollTo(0, 1500)")
    bob.page.wait_for_timeout(200)
    assert bob.page.evaluate(BOX, "#ptt") == before  # it did not move
    assert (
        bob.page.evaluate(
            "getComputedStyle(document.querySelector('.controls')).position"
        )
        == "fixed"
    )
    assert before[1] + before[3] <= bob.page.evaluate("innerHeight")  # fully on screen


def test_the_queue_and_the_rules_are_tabs_on_top(duo: Duo) -> None:
    _, bob = duo
    assert bob.page.is_visible("#members") and not bob.page.is_visible("#queue-list")
    bob.page.click('.tab[data-tab="queue"]')
    assert bob.page.is_visible("#queue-list") and not bob.page.is_visible("#members")
    assert not bob.page.is_visible("#rules-list")
    bob.page.click('.tab[data-tab="rules"]')
    assert bob.page.is_visible("#rules-list") and not bob.page.is_visible("#queue-list")
    assert bob.page.is_visible("#ptt")  # the talk bar follows you to every tab
    bob.page.click('.tab[data-tab="meeting"]')
    assert bob.page.is_visible("#members")


def test_the_queue_tab_counts_the_people_waiting(duo: Duo) -> None:
    ana, bob = duo
    ana.request()  # ana is called first (she has the claim window to start)...
    bob.request()  # ...so bob waits behind her
    bob.page.wait_for_function(
        "document.getElementById('queue-count').textContent === '1'", timeout=1500
    )


def test_the_header_is_one_row_with_live_and_share_and_the_date_moves_to_the_stage(
    duo: Duo,
) -> None:
    _, bob = duo
    assert not bob.page.is_visible("h1") and not bob.page.is_visible("#today")
    chip, share = bob.page.evaluate(BOX, "#live-chip"), bob.page.evaluate(BOX, "#share")
    assert abs((chip[1] + chip[3] / 2) - (share[1] + share[3] / 2)) < 6  # same row
    date, face = (
        bob.page.evaluate(BOX, "#stage-date"),
        bob.page.evaluate(BOX, "#stage-avatar"),
    )
    assert bob.page.inner_text("#stage-date") == bob.page.inner_text("#today") != ""
    assert (
        abs((date[0] + date[2] / 2) - (face[0] + face[2] / 2)) < 6
    )  # centered where the spotlight is


def test_the_desktop_keeps_its_title_and_has_no_tabs(duo: Duo) -> None:
    ana, _ = duo
    assert (
        ana.page.is_visible("h1")
        and not ana.page.is_visible(".tabs")
        and not ana.page.is_visible("#stage-date")
    )
    assert ana.page.is_visible("#queue-list")
