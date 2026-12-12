"""Hub: meetings are created explicitly and guarded by a creator token."""

import asyncio
import re

from ptt_call.hub import Hub
from ptt_call.protocol import NAME
from tests.room_support import Inbox


def test_create_returns_a_code_a_token_and_a_room() -> None:
    hub = Hub(turn_limit=60)
    code, token = hub.create()
    assert re.fullmatch(NAME, code) and re.fullmatch(NAME, token)
    assert hub.get(code) is hub.rooms[code]


def test_codes_and_tokens_are_unique() -> None:
    hub = Hub(turn_limit=60)
    meetings = [hub.create() for _ in range(50)]
    assert len({c for c, _ in meetings}) == 50 and len({t for _, t in meetings}) == 50


def test_creator_token_is_checked_per_meeting() -> None:
    hub = Hub(turn_limit=60)
    (a, ta), (b, tb) = hub.create(), hub.create()
    assert hub.is_creator(a, ta) and hub.is_creator(b, tb)
    assert not hub.is_creator(a, tb) and not hub.is_creator(b, ta)


def test_unknown_meeting_and_empty_token_are_never_creators() -> None:
    hub = Hub(turn_limit=60)
    code, _ = hub.create()
    assert hub.get("nope") is None
    assert not hub.is_creator("nope", "") and not hub.is_creator(code, "")


def test_meeting_survives_when_everyone_leaves() -> None:
    hub = Hub(turn_limit=60)
    code, _ = hub.create()
    room = hub.rooms[code]
    asyncio.run(room.join("ana", Inbox(), 0))
    asyncio.run(room.leave("ana", 1))
    assert hub.get(code) is room


def test_a_meeting_can_be_created_with_its_own_rules() -> None:
    hub = Hub(turn_limit=60, claim_limit=7)
    code, _ = hub.create(0, turn_limit=30, claim_limit=5)
    floor = hub.rooms[code].floor
    assert (floor.turn_limit, floor.claim_limit) == (30, 5)


def test_rules_left_out_fall_back_to_the_hub_defaults() -> None:
    hub = Hub(turn_limit=60, claim_limit=7)
    code, _ = hub.create(0, turn_limit=45)
    floor = hub.rooms[code].floor
    assert (floor.turn_limit, floor.claim_limit) == (45, 7)
