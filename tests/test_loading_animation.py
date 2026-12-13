"""The entering animation is served from the project's animation/ folder and can be switched off (ADR 0036)."""

from pathlib import Path

import pytest
from starlette.testclient import TestClient

from ptt_call import pages
from ptt_call.server import create_app

FILE = Path(__file__).parent.parent / "animation" / "loading.html"


def test_the_animation_file_is_served_where_the_page_asks_for_it(
    client: TestClient,
) -> None:
    res = client.get("/animation/loading.html")
    assert res.status_code == 200 and res.headers["content-type"].startswith(
        "text/html"
    )
    assert res.content == FILE.read_bytes()
    assert (
        res.headers["cache-control"] == "no-cache"
    )  # a designer can replace the file and see it at once


def test_without_the_file_the_page_gets_a_plain_not_found_and_carries_on(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(pages, "ANIMATION", tmp_path / "missing.html")
    with TestClient(create_app(turn_limit=60)) as client:
        assert client.get("/animation/loading.html").status_code == 404


def test_the_page_says_whether_the_animation_is_on(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert (
        '<meta name="ptt-loading" content="on">' in client.get("/").text
    )  # on by default
    monkeypatch.setenv("PTT_LOADING_ANIMATION", "0")
    assert '<meta name="ptt-loading" content="off">' in client.get("/").text
