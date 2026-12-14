"""Hub: meetings are closed in LiveKit and forgotten when empty for too long, or when ended."""

import asyncio

from ptt_call.hub import Hub
from tests.room_support import Inbox

LIMIT = 100.0


class Recording:
    def __init__(self) -> None:
        self.ended = 0

    async def follow(self, speaker: str | None) -> None:
        return None

    async def open_to(self, users: frozenset[str]) -> None:
        return None

    async def invoke(self, name: str, command: str) -> bool:
        return False

    async def silence(self) -> bool:
        return False

    def forget(self, user: str) -> None:
        return None

    async def agents(self) -> frozenset[str] | None:
        return frozenset()

    async def stop_screen(self, user: str) -> bool:
        return False

    async def tag(self, user: str, role: str) -> None:
        return None

    async def end(self) -> None:
        self.ended += 1


def meeting(now: float = 0) -> tuple[Hub, str, str, Recording]:
    hub = Hub(turn_limit=60)
    hub.empty_limit = LIMIT
    code, token = hub.create(now)
    audio = Recording()
    hub.rooms[code].audio = audio
    return hub, code, token, audio


def tick(hub: Hub, now: float) -> None:
    asyncio.run(hub.tick(now))


def test_a_meeting_nobody_ever_joined_expires_after_the_grace_period() -> None:
    hub, code, token, audio = meeting(now=0)
    tick(hub, LIMIT - 1)
    assert hub.get(code) is not None and audio.ended == 0
    tick(hub, LIMIT)
    assert hub.get(code) is None and audio.ended == 1
    assert not hub.is_creator(code, token)  # the creator token dies with the meeting


def test_the_grace_period_counts_from_the_last_person_leaving() -> None:
    hub, code, _, audio = meeting()
    room = hub.rooms[code]
    asyncio.run(room.join("ana", Inbox(), 5))
    asyncio.run(room.leave("ana", 50))
    tick(hub, 50 + LIMIT - 1)
    assert hub.get(code) is not None
    tick(hub, 50 + LIMIT)
    assert hub.get(code) is None and audio.ended == 1


def test_a_meeting_with_someone_inside_never_expires() -> None:
    hub, code, _, audio = meeting()
    asyncio.run(hub.rooms[code].join("ana", Inbox(), 1))
    tick(hub, 10_000)
    assert hub.get(code) is not None and audio.ended == 0


def test_coming_back_within_the_grace_period_cancels_the_countdown() -> None:
    hub, code, _, _ = meeting()
    room = hub.rooms[code]
    asyncio.run(room.join("ana", Inbox(), 1))
    asyncio.run(room.leave("ana", 10))
    asyncio.run(room.join("ana", Inbox(), 50))
    tick(hub, 10 + LIMIT + 500)
    assert hub.get(code) is not None


def test_an_ended_meeting_is_unreachable_at_once_and_dropped_on_the_next_tick() -> None:
    hub, code, token, audio = meeting()
    asyncio.run(hub.rooms[code].join("ana", Inbox(), 1))
    hub.rooms[code].ended = True  # what Moderation.end does
    assert hub.get(code) is None  # nobody can join it any more
    assert code in hub.rooms and audio.ended == 0
    tick(hub, 2)
    assert code not in hub.rooms and audio.ended == 1
    assert not hub.is_creator(code, token)
    tick(hub, 3)
    assert audio.ended == 1  # closed exactly once
