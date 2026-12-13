"""End-to-end checks of the demo page in real Chrome (desktop ana + iPhone-size bob).

Run: uv run pytest -m e2e --no-cov   (server uses claim limit 2 s, beat limit 3 s)
"""

import time

import pytest

from tests.e2e.helpers import BLUR_JS, DROP_BEATS_JS, Client

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]


def queued_behind_speaker(duo: Duo) -> None:
    """ana speaks, bob asks for the floor and is waiting in the queue."""
    ana, bob = duo
    ana.press()
    bob.until(lambda v: v["holder"] == "ana")
    bob.request()
    assert (
        bob.until(lambda v: v["queueBtn"] == "Leave the queue")["queueBtn"]
        == "Leave the queue"
    )


def test_both_join_and_see_each_other(duo: Duo) -> None:
    ana, _ = duo
    view = ana.view()
    assert view["count"] == "2"
    assert any(m.startswith("you") for m in view["members"]) and "bob" in " ".join(
        view["members"]
    )


def test_speaker_is_visible_and_pressing_while_busy_is_denied(duo: Duo) -> None:
    ana, bob = duo
    ana.press()
    view = bob.until(lambda v: v["holder"] == "ana")
    assert view["ptt"].startswith("Hold to talk")  # no queue yet
    assert "talking" in ana.until(lambda v: "talking" in v["pttClass"])["pttClass"]
    bob.press()
    assert "busy" in bob.until(lambda v: "busy" in v["status"])["status"]


def test_request_shows_queue_list_and_waiting_label(duo: Duo) -> None:
    ana, bob = duo
    queued_behind_speaker(duo)
    view = bob.view()
    assert view["queueItems"] == ["you"]
    assert view["ptt"] == "Waiting…"
    assert ana.until(lambda v: v["queueItems"] == ["bob"])["queueItems"] == ["bob"]


def test_assigned_user_is_highlighted_and_queue_beats_pressing(duo: Duo) -> None:
    ana, bob = duo
    queued_behind_speaker(duo)
    ana.release()
    view = bob.until(
        lambda v: "turn" in v["pttClass"] and "take the turn" in v["timer"]
    )
    assert "Your turn" in view["status"] and view["ptt"].startswith("Your turn")
    ana.press()
    assert "busy" in ana.until(lambda v: "busy" in v["status"])["status"]


def test_unclaimed_turn_is_skipped_after_the_claim_window(duo: Duo) -> None:
    ana, bob = duo
    queued_behind_speaker(duo)
    ana.release()
    start = time.monotonic()
    view = bob.until(lambda v: "skipped" in v["status"], timeout=8)
    assert "skipped" in view["status"]
    assert 1.5 <= time.monotonic() - start <= 6  # claim limit is 2 s in this server


def test_heartbeat_keeps_the_holder_past_the_beat_limit(duo: Duo) -> None:
    ana, bob = duo
    ana.press()
    bob.until(lambda v: v["holder"] == "ana")
    ana.page.wait_for_timeout(4000)  # beat limit is 3 s
    assert bob.view()["holder"] == "ana"


def test_window_blur_releases_the_floor(duo: Duo) -> None:
    ana, bob = duo
    ana.press()
    bob.until(lambda v: v["holder"] == "ana")
    ana.page.evaluate(BLUR_JS)
    assert bob.until(lambda v: v["holder"] == "nobody")["holder"] == "nobody"


def test_missing_heartbeats_lose_the_floor(duo: Duo) -> None:
    ana, bob = duo
    ana.page.evaluate(DROP_BEATS_JS)
    ana.press()
    bob.until(lambda v: v["holder"] == "ana")
    start = time.monotonic()
    view = ana.until(lambda v: "lost" in v["status"], timeout=8)
    assert "lost" in view["status"] and 2.5 <= time.monotonic() - start <= 6
    assert bob.until(lambda v: v["holder"] == "nobody")["holder"] == "nobody"


def test_leaving_updates_the_member_list(duo: Duo) -> None:
    ana, bob = duo
    bob.context.close()
    assert ana.until(lambda v: v["count"] == "1")["count"] == "1"
