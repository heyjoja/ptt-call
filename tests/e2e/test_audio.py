"""E2E with a real LiveKit server: audio flows only from the floor holder (ADR 0011).

Needs `livekit-server` (brew install livekit); skipped otherwise. Chrome uses a fake microphone.
"""

import time

import pytest

from tests.e2e.audio_helpers import connected, force_publish, hear, livekit_rooms
from tests.e2e.helpers import Client
from tests.e2e.net_helpers import drop_connection, meeting_sockets

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("needs_livekit")]
Trio = tuple[Client, Client, Client]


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


def wait_until_gone(env: dict[str, str], code: str, seconds: int = 20) -> bool:
    for _ in range(seconds * 2):
        if code not in livekit_rooms(env):
            return True
        time.sleep(0.5)
    return False


def test_ending_the_meeting_closes_the_livekit_room(
    duo: tuple[Client, Client], livekit_env: dict[str, str]
) -> None:
    ana, bob = duo
    connected(ana, bob)
    assert ana.code in livekit_rooms(livekit_env)
    ana.page.on("dialog", lambda dialog: dialog.accept())
    ana.act("end")
    # Ours happens within a second; LiveKit's own cleanup of an emptied room takes ~20 s.
    assert wait_until_gone(livekit_env, ana.code, seconds=6)


def test_an_empty_meeting_is_closed_in_livekit_after_the_grace_period(
    duo: tuple[Client, Client], livekit_env: dict[str, str]
) -> None:
    ana, bob = duo
    connected(ana, bob)
    assert ana.code in livekit_rooms(livekit_env)
    ana.context.close()
    bob.context.close()  # everybody left: the server's monitor closes the room after 4 s here
    assert wait_until_gone(
        livekit_env, ana.code, seconds=12
    )  # LiveKit alone would take ~20 s


def test_audio_works_again_after_a_reconnect(duo: tuple[Client, Client]) -> None:
    ana, bob = duo
    connected(ana, bob)
    before = meeting_sockets(bob.page)
    drop_connection(
        bob.page
    )  # bob's connection to the meeting drops; he reconnects and rejoins LiveKit
    bob.until(lambda v: meeting_sockets(bob.page) == before + 1, timeout=15)
    connected(bob)
    ana.press()
    assert (
        "Hearing ana"
        in bob.until(lambda v: "Hearing ana" in v["audio"], timeout=20)["audio"]
    )
