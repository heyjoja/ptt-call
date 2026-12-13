"""E2E: everybody sees how good everybody's signal is, from one bit and from silence (ADR 0032).

This server sends heartbeats every 2 s, so a person looks medium after 3 s of silence and bad after 5 s.
"""

import json
import shutil
import tempfile
import time
from collections.abc import Iterator

import pytest
from playwright.sync_api import Browser

from tests.e2e.delay_proxy import DelayProxy
from tests.e2e.helpers import Client
from tests.e2e.restartable import Restartable

pytestmark = pytest.mark.e2e
GREEN, AMBER, RED = "2", "1", "0"


def level(page: Client, user: str) -> str | None:
    return page.page.get_attribute(f'.signal[data-user="{user}"]', "data-level")


def wait_level(page: Client, user: str, want: str, timeout: float = 20) -> None:
    page.page.wait_for_function(
        '([u, w]) => { const e = document.querySelector(`.signal[data-user="${u}"]`); return e && e.dataset.level === w; }',
        arg=[user, want],
        timeout=timeout * 1000,
    )


@pytest.fixture
def quick() -> Iterator[Restartable]:
    data = tempfile.mkdtemp(prefix="ptt-signal-")
    server = Restartable(data)
    server.env["PTT_SIGNAL_EVERY"] = "2"
    server.start()
    yield server
    server.stop()
    shutil.rmtree(data, ignore_errors=True)


@pytest.fixture
def pair(
    browser: Browser, quick: Restartable
) -> Iterator[tuple[Client, Client, DelayProxy]]:
    proxy = DelayProxy(quick.port)
    ana = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "ana")
    bob = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "bob")
    bob.page.set_default_timeout(60000)
    code = ana.join(quick.url)
    bob.join(proxy.url, code)  # bob is behind a proxy so his link can be made bad
    ana.until(lambda v: v["count"] == "2")
    yield ana, bob, proxy
    ana.context.close()
    bob.context.close()
    proxy.stop()


def test_everybody_starts_green_and_every_tile_has_the_icon(
    pair: tuple[Client, Client, DelayProxy],
) -> None:
    ana, bob, _ = pair
    for viewer in (ana, bob):
        for user in ("ana", "bob"):
            wait_level(viewer, user, GREEN, timeout=8)
    assert (
        ana.page.get_attribute('.signal[data-user="bob"]', "aria-label")
        == "Signal: good"
    )


def test_a_bad_link_turns_red_for_everyone_and_green_again_when_it_recovers(
    pair: tuple[Client, Client, DelayProxy],
) -> None:
    ana, bob, proxy = pair
    wait_level(ana, "bob", GREEN, timeout=8)
    proxy.delay = 0.9  # a 1.8 s round trip: bob's own phone judges its signal bad and says so with one bit
    wait_level(ana, "bob", RED, timeout=30)
    assert (
        ana.page.get_attribute('.signal[data-user="bob"]', "aria-label")
        == "Signal: bad"
    )
    wait_level(bob, "bob", RED, timeout=5)  # he sees it too
    proxy.delay = 0.0
    wait_level(ana, "bob", GREEN, timeout=40)


def test_a_person_who_goes_silent_turns_amber_then_red(
    pair: tuple[Client, Client, DelayProxy],
) -> None:
    ana, _, proxy = pair
    wait_level(ana, "bob", GREEN, timeout=8)
    proxy.delay = 1000  # nothing gets through any more, in either direction
    wait_level(ana, "bob", AMBER, timeout=10)  # one late heartbeat
    wait_level(ana, "bob", RED, timeout=10)  # two missed


def test_a_steady_link_costs_the_others_no_messages_at_all(
    browser: Browser, base_url: str
) -> None:
    frames: list[str] = []
    ana = Client(browser.new_context(), "ana")
    ana.page.on(
        "websocket", lambda ws: ws.on("framereceived", lambda f: frames.append(str(f)))
    )
    code = ana.join(base_url)
    bob = Client(browser.new_context(), "bob")
    bob.join(base_url, code)
    ana.until(lambda v: v["count"] == "2")
    wait_level(ana, "bob", GREEN, timeout=10)
    time.sleep(2)
    frames.clear()
    time.sleep(21)  # four heartbeats of the default 5 s
    kinds = [json.loads(f)["type"] for f in frames]
    assert "signal" not in kinds, kinds  # nothing changed, so nobody was told anything
    assert kinds.count("pong") <= 5 and len(kinds) <= 5, (
        kinds
    )  # only the answers to her own heartbeats
    ana.context.close()
    bob.context.close()
