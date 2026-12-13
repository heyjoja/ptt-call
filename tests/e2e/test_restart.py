"""E2E: the server is killed and started again with Chrome open; the meeting comes back from disk (ADR 0030)."""

import shutil
import tempfile
from collections.abc import Callable, Iterator

import pytest
from playwright.sync_api import Browser

from tests.e2e.helpers import Client
from tests.e2e.net_helpers import meeting_sockets
from tests.e2e.restartable import Restartable

pytestmark = pytest.mark.e2e


@pytest.fixture
def servers() -> Iterator[Callable[[bool], Restartable]]:
    made: list[tuple[Restartable, str]] = []

    def make(enabled: bool) -> Restartable:
        data = tempfile.mkdtemp(prefix="ptt-restart-")
        run = Restartable(data, enabled)
        run.start()
        made.append((run, data))
        return run

    yield make
    for run, data in made:
        run.stop()
        shutil.rmtree(data, ignore_errors=True)


def meeting_with_a_raised_hand(
    browser: Browser, server: Restartable
) -> tuple[Client, Client]:
    ana = Client(browser.new_context(viewport={"width": 1200, "height": 800}), "ana")
    bob = Client(browser.new_context(viewport={"width": 1200, "height": 800}), "bob")
    code = ana.join(server.url)
    bob.join(server.url, code)
    ana.until(lambda v: v["count"] == "2")
    ana.page.check("#duplex-switch")
    bob.page.wait_for_function("document.body.dataset.duplex === 'true'")
    bob.request()
    ana.until(lambda v: v["queueItems"] == ["bob"])
    return ana, bob


LIVE_AGAIN = (
    "(n) => window.__sockets.filter((s) => s.url.includes('/ws/')).length > n"
    " && document.getElementById('live-chip').dataset.kind === 'live'"
)


def test_a_restarted_server_gives_the_meeting_back(
    browser: Browser, servers: Callable[[bool], Restartable]
) -> None:
    server = servers(True)
    ana, bob = meeting_with_a_raised_hand(browser, server)
    try:
        before = {c.name: meeting_sockets(c.page) for c in (ana, bob)}
        server.stop()
        server.start()
        for client in (
            ana,
            bob,
        ):  # each page reconnects by itself with its saved session
            client.page.wait_for_function(
                LIVE_AGAIN, arg=before[client.name], timeout=40000
            )
        back = ana.until(lambda v: v["panel"] and v["queueItems"] == ["bob"])
        assert back["panel"], "the main moderator should be a moderator again"
        assert back["queueItems"] == ["bob"]
        assert ana.page.evaluate("document.body.dataset.duplex") == "true"
        assert bob.view()["queueBtn"] == "Lower your hand"  # bob's raised hand survived
    finally:
        ana.context.close()
        bob.context.close()


def test_without_a_data_folder_a_restart_still_ends_the_meeting(
    browser: Browser, servers: Callable[[bool], Restartable]
) -> None:
    server = servers(False)
    ana, bob = meeting_with_a_raised_hand(browser, server)
    try:
        server.stop()
        server.start()
        ana.page.wait_for_function(
            "document.body.dataset.view === 'lobby'", timeout=40000
        )  # nothing to come back to
    finally:
        ana.context.close()
        bob.context.close()
