"""One call, one action, one answer: the voice agent is sent in only when a moderator calls it (ADR 0057)."""

import asyncio

from ptt_call.agent_calls import MAX_CALLS
from ptt_call.audio_gate import RoomAudio
from ptt_call.room import Room
from tests.audio_support import FakeGate
from tests.room_support import Inbox


def meeting(agent: bool = True) -> tuple[Room, dict[str, Inbox], FakeGate]:
    gate, room = FakeGate(), Room(turn_limit=60, beat_limit=1e9)
    room.audio = RoomAudio(gate, "r1")
    if agent:
        room.reserved = ("Aimee",)
    boxes = {"ana": Inbox(), "bob": Inbox()}
    for user, box in boxes.items():
        asyncio.run(room.join(user, box, 0))
    asyncio.run(room.claim_main("ana", 0))
    return room, boxes, gate


def call(room: Room, user: str, kind: str = "aimee", text: str = "saluda") -> None:
    asyncio.run(room.agent_calls.handle(user, kind, text))


def test_a_moderator_call_sends_the_agent_in_once_with_the_command() -> None:
    room, boxes, gate = meeting()
    call(room, "ana", text="  saluda a todos ")
    assert gate.invoked == [("r1", "Aimee", "saluda a todos")]
    assert "aimee" in boxes["bob"].types()  # everybody can see she was called


def test_a_participant_cannot_call_her_and_is_told_so() -> None:
    room, boxes, gate = meeting()
    call(room, "bob")
    assert gate.invoked == [] and boxes["bob"].types()[-1] == "forbidden"


def test_a_second_call_straight_after_is_ignored_and_so_is_an_empty_one() -> None:
    room, _boxes, gate = meeting()
    call(room, "ana", text=" ")
    assert gate.invoked == []
    call(room, "ana", text="uno")
    call(room, "ana", text="dos")  # too soon
    assert [c[2] for c in gate.invoked] == ["uno"]


def test_while_she_is_in_the_call_answering_no_other_call_is_sent() -> None:
    room, _boxes, gate = meeting()
    room.guests = ("Aimee",)
    call(room, "ana")
    assert gate.invoked == []


def test_without_a_voice_agent_set_up_nothing_happens() -> None:
    room, _boxes, gate = meeting(agent=False)
    call(room, "ana")
    call(room, "ana", kind="aimee_stop")
    assert gate.invoked == [] and gate.stopped == []


def test_a_moderator_can_cut_her_off_and_a_participant_cannot() -> None:
    room, boxes, gate = meeting()
    call(room, "bob", kind="aimee_stop")
    assert gate.stopped == [] and boxes["bob"].types()[-1] == "forbidden"
    call(room, "ana", kind="aimee_stop")
    assert gate.stopped == ["r1"]


def test_when_livekit_refuses_nobody_is_told_she_is_coming() -> None:
    room, boxes, gate = meeting()
    gate.fail = True
    call(room, "ana")
    assert "aimee" not in boxes["bob"].types()


def test_the_message_needs_its_text_and_is_limited_in_size() -> None:
    from pydantic import ValidationError

    from ptt_call.session import ClientMsg

    ClientMsg.model_validate({"type": "aimee", "text": "saluda"})
    for bad in ({"type": "aimee"}, {"type": "aimee", "text": "x" * 301}):
        try:
            ClientMsg.model_validate(bad)
        except ValidationError:
            continue
        raise AssertionError(f"accepted {bad!r}")


def test_a_meeting_has_a_budget_of_calls_and_then_she_stays_away() -> None:
    room, _boxes, gate = meeting()
    for number in range(MAX_CALLS + 5):
        room.agent_calls._after = 0.0  # as if the pause between two calls had passed
        call(room, "ana", text=f"orden {number}")
    assert len(gate.invoked) == MAX_CALLS
