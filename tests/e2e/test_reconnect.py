"""E2E: a refresh or a dropped connection does not cost you your place (ADR 0017)."""

import time

import pytest

from tests.e2e.helpers import Client
from tests.e2e.net_helpers import drop_connection, meeting_sockets

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]


def test_refreshing_the_page_brings_you_back_with_your_role(duo: Duo) -> None:
    ana, bob = duo
    ana.page.reload()
    view = ana.until(lambda v: "you (main moderator)" in v["members"])
    assert (
        view["count"] == "2" and ana.page.input_value("#user") == "ana"
    )  # name restored, no clicking
    assert bob.view()["count"] == "2"  # bob never saw ana leave


def test_a_refreshed_moderator_is_still_a_moderator(duo: Duo) -> None:
    ana, bob = duo
    ana.act("appoint", "bob")
    bob.until(lambda v: v["panel"])
    bob.page.reload()
    assert bob.until(
        lambda v: any(m.startswith("you (moderator)") for m in v["members"])
    )["panel"]


def test_a_dropped_connection_reconnects_by_itself_keeping_its_queue_place(
    duo: Duo,
) -> None:
    ana, bob = duo
    ana.press()
    bob.until(lambda v: v["holder"] == "ana")
    bob.request()
    bob.until(lambda v: v["queueItems"] == ["you"])
    before = meeting_sockets(bob.page)
    drop_connection(bob.page)
    ana.release()  # while bob is away or just back: the floor still reaches him
    view = bob.until(lambda v: "turn" in v["pttClass"], timeout=20)
    assert meeting_sockets(bob.page) == before + 1 and "Your turn" in view["status"]


def test_the_meeting_waits_for_you_but_not_forever(duo: Duo) -> None:
    ana, bob = duo
    bob.context.close()
    start = time.monotonic()
    ana.page.wait_for_timeout(1200)
    assert ana.view()["count"] == "2"  # still listed during the grace period (3 s here)
    assert ana.until(lambda v: v["count"] == "1", timeout=10)["count"] == "1"
    assert time.monotonic() - start >= 2.0


def test_an_expired_session_asks_you_to_join_again_instead_of_looping(duo: Duo) -> None:
    _, bob = duo
    bob.page.wait_for_function(  # inside, with his real session already saved: only then is it safe to tamper with it
        f"document.body.dataset.view === 'live' && sessionStorage.getItem('ptt:session:{bob.code}')"
    )
    stale = '{"user": "bob", "resume": "stale"}'
    bob.page.evaluate(f"sessionStorage.setItem('ptt:session:{bob.code}', '{stale}')")
    bob.page.reload()
    assert (
        "expired" in bob.until(lambda v: "expired" in v["status"], timeout=10)["status"]
    )
