"""The entering screen can be switched off from the server (ADR 0036, 0126); it no longer has a file of its own."""

import pytest
from starlette.testclient import TestClient


def test_the_page_says_whether_the_entering_screen_is_on(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert (
        '<meta name="ptt-loading" content="on">' in client.get("/").text
    )  # on by default
    monkeypatch.setenv("PTT_LOADING_ANIMATION", "0")
    assert '<meta name="ptt-loading" content="off">' in client.get("/").text


def test_the_old_animation_file_is_no_longer_served(client: TestClient) -> None:
    assert client.get("/animation/loading.html").status_code == 404
