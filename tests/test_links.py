"""Links and the floor's patience: a slow connection gets more time, never a free floor (ADR 0031)."""

import pytest
from starlette.testclient import TestClient

from ptt_call.links import MAX_SLACK, Links
from ptt_call.moderated_floor import ModeratedFloor
from ptt_call.room import Room


def floor_with_holder(slack: float | None = None) -> ModeratedFloor:
    floor = ModeratedFloor(turn_limit=60, claim_limit=7, beat_limit=3)
    if slack is not None:
        floor.slack["ana"] = slack
    floor.take("ana", 0)
    return floor


def test_without_slack_a_silent_holder_loses_the_floor_after_the_beat_limit() -> None:
    floor = floor_with_holder()
    assert floor.tick(2.9) == [] and floor.tick(3.0)[0] == ("lost", "ana")


def test_a_holder_on_a_slow_link_gets_that_much_longer_before_the_floor_is_lost() -> (
    None
):
    floor = floor_with_holder(slack=4)
    assert floor.tick(6.9) == []  # 3 s of patience plus 4 s of slack
    assert floor.tick(7.0)[0] == ("lost", "ana")


def test_the_turn_limit_is_never_stretched() -> None:
    floor = floor_with_holder(slack=20)
    floor.beat("ana", 59)
    assert floor.tick(60)[0] == ("expired", "ana")


def test_a_person_called_from_the_queue_gets_more_time_to_answer_on_a_slow_link() -> (
    None
):
    floor = ModeratedFloor(turn_limit=60, claim_limit=7, beat_limit=3)
    floor.take("ana", 0)
    floor.slack["bob"] = 5
    floor.enqueue("bob", 1)
    floor.release("ana", 2)  # bob is called: 7 s + 5 s
    assert floor.tick(13.9) == [] and floor.tick(14.0)[0] == ("skipped", "bob")


def test_the_room_turns_a_reported_round_trip_into_slack_and_forgets_it_on_leaving() -> (
    None
):
    room = Room(turn_limit=60)
    room.links.note("ana", 1500)
    assert room.floor.slack["ana"] == pytest.approx(3.0)  # twice the round trip
    room.links.note("ana", None)  # a client that did not measure yet changes nothing
    assert room.floor.slack["ana"] == pytest.approx(3.0)
    room.links.forget("ana")
    assert "ana" not in room.floor.slack


def test_slack_is_capped_so_a_wild_report_cannot_hold_the_floor_hostage() -> None:
    floor = ModeratedFloor(turn_limit=60)
    Links(floor).note("ana", 60000)
    assert floor.slack["ana"] == MAX_SLACK


def test_a_ping_carries_the_round_trip_and_the_pong_gives_the_id_back(
    client: TestClient, room: str
) -> None:
    with client.websocket_connect(f"/ws/{room}?user=bob") as bob:
        bob.receive_json()
        bob.send_json({"type": "ping", "id": 7, "rtt": 1200})
        assert bob.receive_json() == {"type": "pong", "id": 7}
        assert client.app.state.hub.rooms[room].floor.slack["bob"] == pytest.approx(2.4)  # type: ignore[attr-defined]


def test_nonsense_round_trips_are_refused(client: TestClient, room: str) -> None:
    with client.websocket_connect(f"/ws/{room}?user=bob") as bob:
        bob.receive_json()
        for rtt in (-1, 10**9):
            bob.send_json({"type": "ping", "rtt": rtt})
            assert bob.receive_json()["type"] == "error"
