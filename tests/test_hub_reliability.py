"""Hub: one bad room cannot stop the others, and meeting codes never collide (ADR 0016)."""

import asyncio
import itertools
import logging
import secrets
import time
from collections.abc import Iterator

import pytest

from ptt_call.hub import Hub
from ptt_call.room import Room
from tests.room_support import Inbox


class BrokenRoom(Room):
    async def tick(self, now: float) -> None:
        raise RuntimeError("boom")


class HangingRoom(Room):
    async def tick(self, now: float) -> None:
        await asyncio.sleep(3600)


def hub_with(*extra: tuple[str, Room]) -> tuple[Hub, Inbox]:
    """A hub with a healthy room whose speaker's turn is over by t=100, plus `extra` rooms."""
    hub = Hub(turn_limit=60, beat_limit=1e9)
    good = hub.rooms[hub.create()[0]]
    inbox = Inbox()
    asyncio.run(good.join("ana", inbox, 0))
    asyncio.run(good.handle("ana", "take", 0))
    hub.rooms.update(dict(extra))
    return hub, inbox


def test_a_failing_room_does_not_stop_the_others() -> None:
    hub, inbox = hub_with(("bad", BrokenRoom(60)))
    asyncio.run(hub.tick(100))  # must not raise
    assert inbox.types()[-1] == "expired"


def test_a_failing_room_is_reported_once_not_every_tick(
    caplog: pytest.LogCaptureFixture,
) -> None:
    hub, _ = hub_with(("bad", BrokenRoom(60)))
    with caplog.at_level(logging.DEBUG, logger="ptt_call.hub"):
        for now in (100, 101, 102):
            asyncio.run(hub.tick(now))
    assert len([r for r in caplog.records if r.levelno >= logging.ERROR]) == 1


def test_a_room_that_hangs_is_cut_off_by_the_tick_budget() -> None:
    hub, inbox = hub_with(("stuck", HangingRoom(60)))
    hub.tick_budget = 0.05
    started = time.monotonic()
    asyncio.run(hub.tick(100))
    assert time.monotonic() - started < 1.0 and inbox.types()[-1] == "expired"


def test_several_stuck_rooms_are_cut_off_together_not_one_after_another() -> None:
    hub, inbox = hub_with(*((f"stuck{n}", HangingRoom(60)) for n in range(4)))
    hub.tick_budget = 0.15
    started = time.monotonic()
    asyncio.run(hub.tick(100))
    assert (
        time.monotonic() - started < 0.4
    )  # 4 x 0.15 s one after another would be 0.6 s
    assert inbox.types()[-1] == "expired"


def codes_then_unique(*first: str) -> Iterator[str]:
    return itertools.chain(first, (f"unique{n}" for n in itertools.count()))


def test_a_meeting_code_that_already_exists_is_never_reused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    codes = codes_then_unique(
        "same", "tok1", "same"
    )  # code, token, then a colliding code
    monkeypatch.setattr(secrets, "token_urlsafe", lambda _n: next(codes))
    hub = Hub(turn_limit=60)
    (first, token), (second, _) = hub.create(), hub.create()
    assert first == "same" and second != "same"
    assert hub.is_creator("same", token)  # the first meeting is untouched
