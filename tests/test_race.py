"""Races: many simultaneous PTT presses must produce exactly one holder."""

import asyncio
from typing import Any

from starlette.testclient import TestClient

from ptt_call.room import Room
from ptt_call.server import create_app

USERS = [f"u{i}" for i in range(10)]


def collector(inbox: list[dict[str, Any]]) -> Any:
    async def send(msg: dict[str, Any]) -> None:
        inbox.append(msg)

    return send


def test_ten_simultaneous_presses_have_exactly_one_winner() -> None:
    inboxes: dict[str, list[dict[str, Any]]] = {u: [] for u in USERS}

    async def scenario() -> Room:
        room = Room(turn_limit=60, beat_limit=1e9)
        for user in USERS:
            await room.join(user, collector(inboxes[user]), 0)
        await asyncio.gather(*(room.handle(u, "take", 0) for u in USERS))
        return room

    room = asyncio.run(scenario())
    types = [m["type"] for m in inboxes["u0"] if m["type"] in ("granted", "denied")]
    assert room.floor.holder == "u0"  # first scheduled press wins, deterministically
    assert types == ["granted"]
    for user in USERS[1:]:
        own = [m["type"] for m in inboxes[user] if m.get("user") == user]
        assert own.count("denied") == 1 and "granted" not in own


def test_simultaneous_press_and_queue_request_never_double_grant() -> None:
    inbox: list[dict[str, Any]] = []

    async def scenario() -> None:
        room = Room(turn_limit=60, beat_limit=1e9)
        await room.join("ana", collector(inbox), 0)
        await room.join("bob", collector([]), 0)
        await asyncio.gather(
            room.handle("ana", "take", 0), room.handle("bob", "queue", 0)
        )

    asyncio.run(scenario())
    assert [m["type"] for m in inbox if m["type"] in ("granted", "assigned")] == [
        "granted"
    ]


def test_two_real_sockets_pressing_together_have_one_winner() -> None:
    with (
        TestClient(create_app(turn_limit=60)) as client,
        client.websocket_connect("/ws/race?user=ana") as ana,
        client.websocket_connect("/ws/race?user=bob") as bob,
    ):
        for _ in range(2):
            ana.receive_json()
        bob.receive_json()
        ana.send_json({"type": "take"})
        bob.send_json({"type": "take"})
        first = [ana.receive_json(), bob.receive_json()]
        assert [m["type"] for m in first] == ["granted", "granted"]
        winner = first[0]["user"]
        assert first[1]["user"] == winner
        loser = bob if winner == "ana" else ana
        assert loser.receive_json()["type"] == "denied"
