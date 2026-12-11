"""Server: moderation messages over real sockets (ADR 0010, slice 3)."""

from collections.abc import Iterator
from contextlib import ExitStack
from typing import Any

import pytest
from starlette.testclient import TestClient
from starlette.testclient import WebSocketTestSession as Socket

Trio = tuple[Socket, Socket, Socket]


@pytest.fixture
def trio(client: TestClient, meeting: tuple[str, str]) -> Iterator[Trio]:
    """ana = creator (main moderator), bob and cy = participants; inboxes drained."""
    code, token = meeting
    with ExitStack() as stack:
        ana = stack.enter_context(
            client.websocket_connect(f"/ws/{code}?user=ana&token={token}")
        )
        bob = stack.enter_context(client.websocket_connect(f"/ws/{code}?user=bob"))
        cy = stack.enter_context(client.websocket_connect(f"/ws/{code}?user=cy"))
        for sock, count in ((ana, 4), (bob, 2), (cy, 1)):
            for _ in range(count):
                sock.receive_json()
        yield ana, bob, cy


def everyone(trio: Trio) -> list[dict[str, Any]]:
    return [sock.receive_json() for sock in trio]


def test_moderator_cuts_the_speaker_for_everyone(trio: Trio) -> None:
    ana, _, cy = trio
    cy.send_json({"type": "take"})
    everyone(trio)
    ana.send_json({"type": "cut"})
    assert [(m["type"], m["user"]) for m in everyone(trio)] == [("cut", "cy")] * 3


def test_participant_cannot_cut(trio: Trio) -> None:
    _, bob, cy = trio
    cy.send_json({"type": "take"})
    everyone(trio)
    bob.send_json({"type": "cut"})
    assert bob.receive_json()["type"] == "forbidden"


def test_moderator_gives_the_floor_to_the_front_of_the_queue(trio: Trio) -> None:
    ana, _, cy = trio
    cy.send_json({"type": "take"})
    everyone(trio)
    ana.send_json({"type": "give", "target": "bob"})
    assert [m["queue"] for m in everyone(trio)] == [["bob"]] * 3


def test_moderator_changes_the_meeting_limits(trio: Trio) -> None:
    ana, _, _ = trio
    ana.send_json({"type": "limits", "turn": 30, "claim": 5})
    assert [m["limits"] for m in everyone(trio)] == [{"turn": 30, "claim": 5}] * 3


def test_an_appointed_moderator_can_cut(trio: Trio) -> None:
    ana, bob, cy = trio
    ana.send_json({"type": "appoint", "target": "bob"})
    everyone(trio)
    cy.send_json({"type": "take"})
    everyone(trio)
    bob.send_json({"type": "cut"})
    assert everyone(trio)[0]["type"] == "cut"


@pytest.mark.parametrize(
    "msg",
    [
        {"type": "give"},
        {"type": "move", "target": "bob"},
        {"type": "remove"},
        {"type": "limits"},
        {"type": "limits", "turn": -5},
        {"type": "limits", "claim": 0},
    ],
)
def test_incomplete_or_invalid_moderation_messages_get_an_error(
    trio: Trio, msg: dict[str, Any]
) -> None:
    ana, _, _ = trio
    ana.send_json(msg)
    assert ana.receive_json() == {"type": "error"}
