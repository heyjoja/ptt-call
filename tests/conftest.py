"""Fixtures shared by the server-level tests."""

from collections.abc import Iterator

import pytest
from starlette.testclient import TestClient

from ptt_call.server import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app(turn_limit=60)) as c:
        yield c


@pytest.fixture
def meeting(client: TestClient) -> tuple[str, str]:
    """(code, creator token) of a freshly created meeting."""
    body = client.post("/meetings").json()
    return body["code"], body["token"]


@pytest.fixture
def room(meeting: tuple[str, str]) -> str:
    return meeting[0]
