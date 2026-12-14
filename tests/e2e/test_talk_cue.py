"""E2E: tell the speaker when to start, and do not cut them off the instant they let go (ADR 0019).

Needs `livekit-server`: the cue waits for the microphone to be live in LiveKit.
"""

import pytest

from tests.e2e.audio_helpers import connected, hear
from tests.e2e.helpers import Client

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("needs_livekit")]
Duo = tuple[Client, Client]


def start_talking(ana: Client, bob: Client) -> None:
    connected(ana, bob)
    ana.press()
    ana.until(lambda v: v["ptt"] == "Speak now", timeout=15)


def test_pressing_says_wait_then_speak_now_once_the_listeners_are_receiving(
    duo: Duo,
) -> None:
    ana, bob = duo
    connected(ana, bob)
    ana.press()
    waiting = ana.until(lambda v: v["ptt"].startswith("Wait"), timeout=5)
    assert "talking" not in waiting["pttClass"]  # not green yet: do not speak
    live = ana.until(lambda v: v["ptt"] == "Speak now", timeout=15)
    assert "talking" in live["pttClass"]
    heard = bob.until(
        lambda v: "Hearing ana" in v["audio"], timeout=1
    )  # already reaching bob
    assert "Hearing ana" in heard["audio"]


def test_the_floor_and_the_audio_last_through_the_release_tail(duo: Duo) -> None:
    ana, bob = duo
    start_talking(ana, bob)
    before = hear(bob)[0]["bytes"]
    ana.release()
    ana.page.wait_for_timeout(60)  # inside the tail (at least 150 ms, ADR 0078)
    assert "Finishing" in ana.view()["ptt"] and bob.view()["holder"] == "ana"
    assert hear(bob)[0]["bytes"] > before  # the last words are still going out
    assert (
        bob.until(lambda v: v["holder"] == "nobody", timeout=5)["holder"] == "nobody"
    )  # then it ends


def test_pressing_again_during_the_tail_keeps_the_turn(duo: Duo) -> None:
    ana, bob = duo
    start_talking(ana, bob)
    ana.release()
    ana.page.wait_for_timeout(60)  # inside the shortest tail
    ana.press()  # changed my mind: still talking
    ana.page.wait_for_timeout(1500)  # well past the end of the first tail
    assert bob.view()["holder"] == "ana" and "Speak now" in ana.view()["ptt"]
    assert "Hearing ana" in bob.view()["audio"]
