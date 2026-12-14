"""Polls: moderators open them, everybody votes in secret, only the counts are shared (ADR 0073)."""

import sqlite3
from pathlib import Path
from typing import Any

import pytest
from starlette.testclient import TestClient

from ptt_call.poll_store import PollStore
from ptt_call.polls import Polls

SECRET_A, SECRET_B = "a" * 20, "b" * 20


def opened(allow_change: bool = False) -> Polls:
    polls = Polls()
    assert polls.open("Lunch?", ["Pizza", "Sushi", "Salad"], allow_change)
    return polls


def test_a_poll_needs_a_question_and_at_least_two_real_options() -> None:
    polls = Polls()
    assert not polls.open("", ["a", "b"], False)
    assert not polls.open("Q", ["only"], False)
    assert not polls.open("Q", ["a", "  "], False)  # a blank option is not one
    assert polls.open("Q", [" a ", "b", "", "c"], False)
    assert (polls.public() or {})["options"] == ["a", "b", "c"]


def test_votes_are_counted_and_each_person_votes_once() -> None:
    polls = opened()
    assert polls.vote("ana", 0, SECRET_A) == "ok"
    assert polls.vote("bob", 0, SECRET_B) == "ok"
    assert polls.vote("ana", 1, SECRET_A) == "voted"  # this poll does not allow changes
    shown = polls.public() or {}
    assert shown["counts"] == [2, 0, 0] and shown["total"] == 2
    assert polls.has_voted("ana") and not polls.has_voted("cy")


def test_a_poll_that_allows_it_lets_a_person_change_their_vote_with_their_ballot() -> (
    None
):
    polls = opened(allow_change=True)
    polls.vote("ana", 0, SECRET_A)
    assert polls.vote("ana", 2, SECRET_A) == "ok"
    assert (polls.public() or {})["counts"] == [0, 0, 1]
    assert (
        polls.vote("ana", 1, SECRET_B) == "voted"
    )  # without the ballot nobody can change it
    assert (polls.public() or {})["counts"] == [0, 0, 1]


def test_nothing_shared_says_who_voted_for_what() -> None:
    polls = opened()
    polls.vote("ana", 1, SECRET_A)
    shown = polls.public() or {}
    assert set(shown) == {
        "id",
        "question",
        "options",
        "allow_change",
        "status",
        "counts",
        "total",
    }
    assert "ana" not in repr(shown) and SECRET_A not in repr(shown)


def test_a_closed_poll_takes_no_votes_and_a_hidden_one_is_not_shown() -> None:
    polls = opened()
    polls.close()
    assert polls.vote("ana", 0, SECRET_A) == "closed"
    assert (polls.public() or {})["status"] == "closed"
    polls.hide()
    assert polls.public() is None


def test_an_option_that_does_not_exist_is_refused() -> None:
    assert opened().vote("ana", 7, SECRET_A) == "invalid"


def test_a_new_poll_replaces_the_old_one_and_starts_from_zero() -> None:
    polls = opened()
    polls.vote("ana", 0, SECRET_A)
    assert polls.open("Next?", ["x", "y"], False)
    shown = polls.public() or {}
    assert (shown["question"], shown["counts"]) == ("Next?", [0, 0])
    assert polls.vote("ana", 1, SECRET_A) == "ok"  # a new poll, a new vote


def test_polls_come_back_after_a_restart_and_the_file_never_holds_who_voted_what(
    tmp_path: Path,
) -> None:
    conn = sqlite3.connect(tmp_path / "chat.sqlite")
    polls = Polls(PollStore(conn), salt="room1")
    polls.open("Lunch?", ["Pizza", "Sushi"], True)
    polls.vote("ana", 1, SECRET_A)
    polls.vote("bob", 1, SECRET_B)
    conn.commit()
    again = Polls(PollStore(conn), salt="room1")
    assert (again.public() or {})["counts"] == [0, 2]
    assert (
        again.has_voted("ana") and again.vote("ana", 0, SECRET_A) == "ok"
    )  # the ballot still works
    dump = "\n".join(conn.iterdump())
    assert "ana" not in dump and "bob" not in dump and SECRET_A not in dump


@pytest.fixture
def poll_room(client: TestClient, meeting: tuple[str, str]) -> tuple[str, str]:
    return meeting


def until(ws: Any, kind: str) -> dict[str, Any]:
    while (msg := ws.receive_json())["type"] != kind:
        pass
    found: dict[str, Any] = msg
    return found


def three(client: TestClient, code: str, token: str) -> Any:
    from contextlib import ExitStack

    stack = ExitStack()
    ana = stack.enter_context(
        client.websocket_connect(f"/ws/{code}?user=ana&token={token}")
    )
    bob = stack.enter_context(client.websocket_connect(f"/ws/{code}?user=bob"))
    return stack, ana, bob


OPEN = {
    "type": "poll_open",
    "question": "Lunch?",
    "options": ["Pizza", "Sushi"],
    "allow_change": False,
}


def test_a_moderator_opens_a_poll_and_everybody_sees_it_and_votes(
    client: TestClient, poll_room: tuple[str, str]
) -> None:
    stack, ana, bob = three(client, *poll_room)
    with stack:
        ana.send_json(OPEN)
        for ws in (ana, bob):
            poll = until(ws, "poll")["poll"]
            assert (poll["question"], poll["counts"], poll["status"]) == (
                "Lunch?",
                [0, 0],
                "open",
            )
        bob.send_json({"type": "poll_vote", "option": 1, "ballot": SECRET_B})
        reply = until(bob, "poll_you")
        assert (reply["voted"], reply["result"]) == (
            True,
            "ok",
        )  # how it went, never for what
        assert until(ana, "poll")["poll"]["counts"] == [
            0,
            1,
        ]  # the moderator sees the count, nothing else
        bob.send_json({"type": "poll_me"})
        assert until(bob, "poll_you")["voted"] is True


def test_a_participant_cannot_open_or_close_a_poll(
    client: TestClient, poll_room: tuple[str, str]
) -> None:
    stack, ana, bob = three(client, *poll_room)
    with stack:
        bob.send_json(OPEN)
        assert until(bob, "forbidden")["type"] == "forbidden"
        ana.send_json(OPEN)
        until(bob, "poll")
        bob.send_json({"type": "poll_close"})
        assert until(bob, "forbidden")["type"] == "forbidden"


@pytest.mark.parametrize(
    "bad",
    [
        {"options": ["only one"]},
        {"options": ["a"] * 13},
        {"question": ""},
        {"allow_change": "maybe"},
    ],
)
def test_a_malformed_poll_is_refused(
    client: TestClient, poll_room: tuple[str, str], bad: dict[str, Any]
) -> None:
    stack, ana, _bob = three(client, *poll_room)
    with stack:
        ana.send_json({**OPEN, **bad})
        while (msg := ana.receive_json())["type"] not in ("error", "poll"):
            pass
        assert msg["type"] == "error"


def test_close_hide_and_a_new_poll_follow_each_other(
    client: TestClient, poll_room: tuple[str, str]
) -> None:
    stack, ana, bob = three(client, *poll_room)
    with stack:
        ana.send_json(OPEN)
        until(bob, "poll")
        ana.send_json({"type": "poll_close"})
        assert until(bob, "poll")["poll"]["status"] == "closed"
        bob.send_json({"type": "poll_vote", "option": 0, "ballot": SECRET_B})
        assert until(bob, "poll_you")["voted"] is False  # too late
        ana.send_json({"type": "poll_hide"})
        assert until(bob, "poll")["poll"] is None
        ana.send_json({**OPEN, "question": "Again?"})
        assert until(bob, "poll")["poll"]["question"] == "Again?"


def test_a_meeting_that_comes_back_from_disk_still_has_its_poll(tmp_path: Path) -> None:
    from ptt_call.hub import Hub
    from ptt_call.restore import restore_room

    hub = Hub(turn_limit=60)
    hub.data_dir = tmp_path
    code, _ = hub.create(0.0)
    room = hub.rooms[code]
    room.polls.open("Lunch?", ["Pizza", "Sushi"], False)
    room.polls.vote("ana", 0, SECRET_A)
    room.store.close()
    again = Hub(turn_limit=60)
    again.data_dir = tmp_path
    back = restore_room(again, code)
    assert back is not None
    assert (back.polls.public() or {})["counts"] == [1, 0] and back.polls.has_voted(
        "ana"
    )
    back.store.close()
