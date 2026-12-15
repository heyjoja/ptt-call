"""The state of a meeting as every message to the pages carries it."""

from typing import TYPE_CHECKING

from ptt_call.members import Msg

if TYPE_CHECKING:
    from ptt_call.room import Room


def snapshot(room: "Room", now: float) -> Msg:
    """What every message to the pages carries: the whole state of the meeting."""
    return {
        "holder": room.floor.holder,
        "pending": room.floor.pending,
        "queue": room.hands.order if room.duplex else list(room.floor.queue),
        "remaining": room.floor.remaining(now),
        "members": sorted(room.members),
        "roles": dict(room.roles.by_user),
        "limits": {"turn": room.floor.turn_limit, "claim": room.floor.claim_limit},
        "duplex": room.duplex,
        "elapsed": max(0.0, now - room.started),
        "board": room.board_on,
        "title": room.about.title,
        "agenda": list(room.about.agenda),
        "poll": room.polls.public(),  # the counts only: never who voted for what (ADR 0073)
        "guests": list(room.guests),
        "recording": room.recorder.on,  # a moderator is saving the audio (ADR 0084)
        "can_record": room.recorder.available,
        "reserved": list(room.reserved),  # a voice agent can be called here (ADR 0057)
    }
