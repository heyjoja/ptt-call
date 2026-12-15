"""When a meeting ends its pictures, whiteboard and notes are kept in the meeting's folder in the S3 storage (ADR 0086)."""

import asyncio
import base64
from datetime import datetime
from pathlib import Path

import pytest

from ptt_call.archive import Archive, Keep, collect, facts
from ptt_call.board_svg import board_svg
from ptt_call.ficha import CallFacts, length
from ptt_call.hub import Hub
from ptt_call.local_files import forget
from ptt_call.notes_pdf import notes_pdf
from ptt_call.pdf_doc import Line, make_pdf
from ptt_call.recording_config import RecordingConfig
from ptt_call.s3_http import S3Call, signed
from ptt_call.s3_put import Upload
from ptt_call.store_types import About, Person
from ptt_call.whiteboard import CIRCLE, LINE, RECT, TEXT, Draft, Stroke
from tests.room_support import Inbox

JPEG = base64.b64encode(b"\xff\xd8\xff\xe0" + b"x" * 50).decode()
CFG = RecordingConfig("https://s3.example.com", "de", "zone", "zone", "secret")


def meeting(tmp_path: Path) -> tuple[Hub, str]:
    hub = Hub(turn_limit=60)
    hub.data_dir = tmp_path
    code, _ = hub.create(0.0)
    return hub, code


def test_an_empty_meeting_keeps_nothing(tmp_path: Path) -> None:
    hub, code = meeting(tmp_path)
    assert collect(code, hub.rooms[code], 5.0) == []


def test_pictures_whiteboard_and_notes_go_in_the_meeting_folder(tmp_path: Path) -> None:
    hub, code = meeting(tmp_path)
    room = hub.rooms[code]
    room.snapshots.save("ana", JPEG, 10.0)
    room.board.add("ana", Draft(1, 6, (0, 0, 10, 10), LINE))
    room.notes.set("ana", "<p>Hola</p>")
    keys = sorted(u.key for u in collect(code, room, 5.0))
    assert keys[0].startswith(f"{code}/") and keys[0].endswith(".jpg")
    assert keys[1:] == [f"{code}/notes.pdf", f"{code}/whiteboard.svg"]
    assert not any(
        "/record/" in key for key in keys
    )  # the audio is put there by LiveKit


def test_the_archive_sends_everything_and_one_failure_does_not_stop_the_rest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[str] = []

    async def fake_put(cfg: RecordingConfig, upload: Upload) -> None:
        if upload.key.endswith("a"):
            raise OSError("refused")
        sent.append(upload.key)

    monkeypatch.setattr("ptt_call.archive.put_object", fake_put)
    uploads = [Upload("c/a", b"1", "x"), Upload("c/b", b"2", "x")]
    done: list[int] = []
    asyncio.run(Archive(CFG)._send(Keep("c", uploads, []), lambda: done.append(1)))
    assert sent == ["c/b"] and done == []  # one failed: the local folder stays


def test_a_signed_request_names_the_bucket_in_the_path_and_signs_the_body() -> None:
    request = signed(
        CFG, S3Call("PUT", "c o/notes.pdf", body=b"data", kind="application/pdf")
    )
    assert request.full_url == "https://s3.example.com/zone/c%20o/notes.pdf"
    assert (request.get_header("Authorization") or "").startswith(
        "AWS4-HMAC-SHA256 Credential=zone/"
    )
    assert request.get_method() == "PUT"


def test_the_whiteboard_is_one_svg_with_every_shape_and_nothing_when_empty() -> None:
    assert board_svg([]) is None
    shapes = [
        Stroke(1, "a", 0, 3, (0, 0, 5, 5, 9, 2)),
        Stroke(2, "a", 1, 3, (0, 0, 10, 10), LINE),
        Stroke(3, "a", 2, 3, (0, 0, 10, 10), RECT),
        Stroke(4, "a", 3, 3, (0, 0, 10, 0), CIRCLE),
        Stroke(5, "a", 4, 6, (5, 5), TEXT, "a<b"),
    ]
    svg = board_svg(shapes) or ""
    assert all(
        tag in svg for tag in ("<polyline", "<line", "<rect", "<circle", "<text")
    )
    assert "a&lt;b" in svg  # a text can never inject markup


def sheet(people: tuple[Person, ...] = ()) -> CallFacts:
    start = datetime(2026, 12, 14, 20, 15)
    return CallFacts("abc123", About("Daily", ("Status",)), start, 3725.0, people)


def test_the_pdf_starts_with_the_fact_sheet_and_then_the_notes() -> None:
    people = (Person("Ana", "main", False), Person("Beto", "participant", False))
    pdf = (
        notes_pdf("<h2>Plan</h2><p>Revisar</p><ul><li>Uno</li></ul>", sheet(people))
        or b""
    )
    assert pdf.startswith(b"%PDF-1.4") and pdf.rstrip().endswith(b"%%EOF")
    for text in (
        b"Ficha de la llamada",
        b"abc123",
        b"Daily",
        b"1 h 02 min",
        b"Ana (moderador principal)",
        b"Beto",
        b"Status",
        b"Plan",
        b"Uno",
    ):
        assert text in pdf, text


def test_a_call_nobody_wrote_notes_in_still_gets_its_sheet_and_an_empty_one_nothing() -> (
    None
):
    assert b"No se escribieron notas." in (
        notes_pdf("", sheet((Person("Ana", "main", False),))) or b""
    )
    assert notes_pdf("<p>  </p>", sheet()) is None


def test_how_long_a_call_lasted_reads_naturally() -> None:
    assert [length(s) for s in (40, 720, 3725)] == ["40 s", "12 min", "1 h 02 min"]


def test_a_long_note_goes_on_to_more_pages() -> None:
    pdf = make_pdf([Line(f"line {n}") for n in range(200)])
    assert pdf.count(b"/Type /Page ") >= 3


def test_a_meeting_that_ends_is_handed_to_the_archive(tmp_path: Path) -> None:
    kept: list[str] = []

    class Fake:
        def keep(self, kept_: Keep, done: object) -> None:
            kept.append(kept_.code)

    hub, code = meeting(tmp_path)
    hub.archive = Fake()  # type: ignore[assignment]
    hub.empty_limit = 1.0
    asyncio.run(hub.tick(5.0))  # empty for longer than the limit
    assert kept == [code] and code not in hub.rooms


def test_the_sheet_counts_everybody_who_came_and_how_long_it_lasted(
    tmp_path: Path,
) -> None:
    hub, code = meeting(tmp_path)
    room = hub.rooms[code]
    asyncio.run(room.join("Ana", Inbox(), 0.0))
    asyncio.run(room.leave("Ana", 90.0))  # the last one leaves at 90 s
    called = facts(code, room, 400.0)
    assert [p.user for p in called.people] == ["Ana"] and called.seconds == 90.0


def test_the_local_folder_is_forgotten_only_for_a_plain_closed_meeting(
    tmp_path: Path,
) -> None:
    (tmp_path / "abc").mkdir()
    (tmp_path / "keep").mkdir()
    forget(tmp_path, "abc", {"abc"})  # opened again meanwhile
    forget(tmp_path, "../x", set())
    forget(tmp_path, "", set())
    assert (tmp_path / "abc").exists() and (tmp_path / "keep").exists()
    forget(tmp_path, "abc", set())
    forget(None, "keep", set())
    assert not (tmp_path / "abc").exists() and (tmp_path / "keep").exists()


def test_once_everything_is_sent_the_folder_goes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fake_put(cfg: RecordingConfig, upload: Upload) -> None:
        return None

    monkeypatch.setattr("ptt_call.archive.put_object", fake_put)
    done: list[int] = []
    asyncio.run(
        Archive(CFG)._send(
            Keep("c", [Upload("c/a", b"1", "x")], []), lambda: done.append(1)
        )
    )
    assert done == [1]
