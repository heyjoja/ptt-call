"""Meeting notes: one rich-text document for everybody, cleaned by the server, saved with the meeting (ADR 0074)."""

import sqlite3
from pathlib import Path
from typing import Any

import pytest
from starlette.testclient import TestClient

from ptt_call.notes import Notes
from ptt_call.notes_html import clean
from ptt_call.notes_store import NotesStore


@pytest.mark.parametrize(
    ("dirty", "expected"),
    [
        ("<p>hi</p>", "<p>hi</p>"),
        (
            "<b>bold</b> and <i>italic</i> and <u>under</u>",
            "<strong>bold</strong> and <em>italic</em> and <u>under</u>",
        ),
        ("<h1>Title</h1><h3>Sub</h3>", "<h2>Title</h2><h3>Sub</h3>"),
        ("<ul><li>a</li><li>b</li></ul>", "<ul><li>a</li><li>b</li></ul>"),
        ('<p onclick="steal()" style="x">hi</p>', "<p>hi</p>"),  # no attribute survives
        ("<script>alert(1)</script>ok", "ok"),  # a script goes with its content
        ("<style>p{}</style><p>ok</p>", "<p>ok</p>"),
        ('<a href="javascript:alert(1)">link</a>', "link"),  # a link is only its words
        ("<img src=x onerror=alert(1)>text", "text"),
        ("1 < 2 & 3 > 2", "1 &lt; 2 &amp; 3 &gt; 2"),
        ("<p>open <b>never closed", "<p>open <strong>never closed</strong></p>"),
        ("a<br>b<br/>c", "a<br>b<br>c"),
        ("</div></p>stray", "stray"),
    ],
)
def test_only_plain_formatting_survives_the_cleaning(dirty: str, expected: str) -> None:
    assert clean(dirty) == expected


def test_nesting_is_capped_so_nobody_can_build_a_tower_for_everybody_else() -> None:
    assert clean("<ul>" * 100 + "x").count("<ul>") <= 20


def test_a_document_gets_a_version_a_cleaned_body_and_its_editor() -> None:
    notes = Notes()
    assert notes.current() is None  # nothing written yet: nothing to send
    assert notes.set("ana", "<b>Plan</b><script>x</script>") == 1
    assert notes.set("bob", "<p>Plan 2</p>") == 2
    assert notes.current() == {"html": "<p>Plan 2</p>", "version": 2, "by": "bob"}


def test_a_document_that_is_too_big_is_refused() -> None:
    assert Notes().set("ana", "<p>" + "x" * 200_000 + "</p>") is None


def test_notes_come_back_after_a_restart(tmp_path: Path) -> None:
    conn = sqlite3.connect(tmp_path / "chat.sqlite")
    Notes(NotesStore(conn)).set("ana", "<p>Agenda</p>")
    conn.commit()
    back = Notes(NotesStore(conn))
    assert back.current() == {"html": "<p>Agenda</p>", "version": 1, "by": "ana"}
    assert back.set("bob", "<p>Agenda 2</p>") == 2  # and it goes on from there


def test_a_meeting_that_comes_back_from_disk_still_has_its_notes(
    tmp_path: Path,
) -> None:
    from ptt_call.hub import Hub
    from ptt_call.restore import restore_room

    hub = Hub(turn_limit=60)
    hub.data_dir = tmp_path
    code, _ = hub.create(0.0)
    hub.rooms[code].notes.set("ana", "<p>Minutes</p>")
    hub.rooms[code].store.close()
    again = Hub(turn_limit=60)
    again.data_dir = tmp_path
    back = restore_room(again, code)
    assert back is not None and (back.notes.current() or {})["html"] == "<p>Minutes</p>"
    back.store.close()


def until(ws: Any, kind: str) -> dict[str, Any]:
    while (msg := ws.receive_json())["type"] != kind:
        pass
    found: dict[str, Any] = msg
    return found


def pair(client: TestClient, meeting: tuple[str, str]) -> Any:
    from contextlib import ExitStack

    stack, (code, token) = ExitStack(), meeting
    ana = stack.enter_context(
        client.websocket_connect(f"/ws/{code}?user=ana&token={token}")
    )
    bob = stack.enter_context(client.websocket_connect(f"/ws/{code}?user=bob"))
    return stack, ana, bob, code


def test_what_one_person_writes_reaches_everybody_else_cleaned_and_they_are_told_it_was_saved(
    client: TestClient, meeting: tuple[str, str]
) -> None:
    stack, ana, bob, _code = pair(client, meeting)
    with stack:
        ana.send_json({"type": "notes_set", "html": "<b>Hi</b><script>x</script>"})
        assert until(ana, "notes_saved")["version"] == 1
        shared = until(bob, "notes")
        assert (shared["html"], shared["version"], shared["by"]) == (
            "<strong>Hi</strong>",
            1,
            "ana",
        )


def test_somebody_who_arrives_later_gets_the_notes_once(
    client: TestClient, meeting: tuple[str, str]
) -> None:
    stack, ana, _bob, code = pair(client, meeting)
    with stack:
        ana.send_json({"type": "notes_set", "html": "<p>Agenda</p>"})
        until(ana, "notes_saved")
        with client.websocket_connect(f"/ws/{code}?user=cy") as cy:
            assert until(cy, "notes")["html"] == "<p>Agenda</p>"


@pytest.mark.parametrize("bad", [{}, {"html": "x" * 130_000}])
def test_a_missing_or_huge_document_is_refused(
    client: TestClient, meeting: tuple[str, str], bad: dict[str, Any]
) -> None:
    stack, ana, _bob, _code = pair(client, meeting)
    with stack:
        ana.send_json({"type": "notes_set", **bad})
        while (msg := ana.receive_json())["type"] not in ("error", "notes_saved"):
            pass
        assert msg["type"] == "error"
