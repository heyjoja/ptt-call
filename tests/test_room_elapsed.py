"""Room: how long the call has been going (ADR 0059)."""

import asyncio

from ptt_call.hub import Hub
from tests.room_support import Inbox, setup


def test_the_snapshot_says_how_long_the_call_has_lasted() -> None:
    hub = Hub(turn_limit=60)
    code, _ = hub.create(100.0)
    room, box = hub.rooms[code], Inbox()
    asyncio.run(room.join("ana", box, 145.0))
    assert box.msgs[-1]["elapsed"] == 45.0


def test_a_room_built_without_a_start_never_reports_a_negative_time() -> None:
    _, boxes = setup("ana")
    assert boxes["ana"].msgs[-1]["elapsed"] == 0
