"""E2E with a real LiveKit server: audio flows only from the floor holder (ADR 0011).

Needs `livekit-server` (brew install livekit); skipped otherwise. Chrome uses a fake microphone.
"""

import pytest

from tests.e2e.audio_helpers import force_publish, hear
from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
Trio = tuple[Client, Client, Client]


@pytest.fixture(autouse=True)
def _needs_livekit(livekit_env: dict[str, str] | None) -> None:
    if livekit_env is None:
        pytest.skip("livekit-server is not installed")


def connected(*clients: Client) -> None:
    for client in clients:
        view = client.until(
            lambda v: v["audio"].startswith("Audio: connected"), timeout=15
        )
        assert view["audio"].startswith("Audio: connected"), view["audio"]


def test_everyone_joins_the_audio_room(duo: tuple[Client, Client]) -> None:
    connected(*duo)


def test_listeners_hear_only_the_speaker(duo: tuple[Client, Client]) -> None:
    ana, bob = duo
    connected(ana, bob)
    assert hear(bob) == []  # silence until someone holds the floor
    ana.press()
    assert (
        "Hearing ana"
        in bob.until(lambda v: "Hearing ana" in v["audio"], timeout=15)["audio"]
    )
    assert "Microphone on" in ana.view()["audio"]
    before = hear(bob)[0]["bytes"]
    bob.page.wait_for_timeout(1000)
    assert hear(bob)[0]["bytes"] > before  # real audio packets are arriving
    ana.release()
    assert (
        bob.until(lambda v: "Hearing" not in v["audio"], timeout=10)["audio"]
        == "Audio: connected"
    )
    assert hear(bob) == []


def test_a_listener_cannot_publish_even_when_forced(duo: tuple[Client, Client]) -> None:
    ana, bob = duo
    connected(ana, bob)
    ana.press()
    ana.until(lambda v: "Microphone on" in v["audio"], timeout=15)
    outcome = force_publish(bob)  # skips the UI: only the server-side lock is left
    ana.page.wait_for_timeout(2500)
    assert "Hearing" not in ana.view()["audio"], outcome
    assert hear(ana) == []


def test_the_audio_follows_the_floor_when_it_moves_on(trio: Trio) -> None:
    ana, bob, cy = trio
    connected(ana, bob, cy)
    cy.press()
    ana.until(lambda v: "Hearing cy" in v["audio"], timeout=15)
    bob.request()
    ana.until(lambda v: v["queueItems"] == ["bob"])
    cy.release()
    bob.until(lambda v: "turn" in v["pttClass"])
    bob.press()
    heard = ana.until(lambda v: v["audio"] == "Audio: Hearing bob", timeout=15)["audio"]
    assert heard == "Audio: Hearing bob"  # bob only: cy lost the permission


def test_a_cut_speaker_cannot_keep_publishing(trio: Trio) -> None:
    ana, bob, cy = trio
    connected(ana, bob, cy)
    cy.press()
    ana.until(lambda v: "Hearing cy" in v["audio"], timeout=15)
    ana.act("cut")
    ana.until(lambda v: "Hearing" not in v["audio"], timeout=10)
    outcome = force_publish(
        cy
    )  # cy's own page muted already; this tries the SFU directly
    bob.page.wait_for_timeout(2500)
    assert "Hearing" not in bob.view()["audio"], outcome
    assert hear(ana) == [] and hear(bob) == []
