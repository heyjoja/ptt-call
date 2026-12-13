"""E2E: a phone whose connection went silent (slept, changed network) notices and reconnects by itself (ADR 0024)."""

import pytest

from tests.e2e.helpers import Client
from tests.e2e.net_helpers import meeting_sockets

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]
WAKE = "document.dispatchEvent(new Event('visibilitychange'))"  # what a phone does when you unlock it
SWALLOW_PINGS = """() => { const send = WebSocket.prototype.send;
  WebSocket.prototype.send = function (d) { return String(d).includes('"ping"') ? undefined : send.call(this, d); }; }"""


def test_a_silent_connection_is_dropped_and_reopened_keeping_the_place(
    duo: Duo,
) -> None:
    ana, bob = duo
    before = meeting_sockets(bob.page)
    bob.page.evaluate(SWALLOW_PINGS)  # the link looks open but nothing comes back
    bob.page.evaluate(WAKE)
    bob.page.wait_for_function(
        f"window.__sockets.filter((s) => s.url.includes('/ws/')).length > {before}",
        timeout=9000,
    )
    assert bob.until(lambda v: v["status"] == "connected")["count"] == "2"
    assert ana.view()["count"] == "2"  # ana never saw bob leave


def test_a_healthy_connection_is_left_alone(duo: Duo) -> None:
    _, bob = duo
    before = meeting_sockets(bob.page)
    bob.page.evaluate(WAKE)
    bob.page.wait_for_timeout(4500)  # longer than the time a pong may take
    assert meeting_sockets(bob.page) == before


def test_a_connection_that_receives_but_cannot_send_is_noticed_even_while_news_keeps_arriving(
    duo: Duo,
) -> None:
    """Other people's activity reaches bob all the time, but his own heartbeats and presses vanish."""
    ana, bob = duo
    before = meeting_sockets(bob.page)
    bob.page.evaluate(SWALLOW_PINGS)
    bob.page.evaluate(WAKE)
    for _ in range(24):  # ana keeps the room busy: every one of these reaches bob
        ana.request()
        ana.page.wait_for_timeout(250)
        if meeting_sockets(bob.page) > before:
            break
    assert (
        meeting_sockets(bob.page) > before
    )  # the news did not hide that his own messages go nowhere
