"""Server: the page is served at / and at the shareable meeting link /m/<code> (ADR 0013)."""

import pytest
from starlette.testclient import TestClient


def test_the_meeting_link_serves_the_page(client: TestClient, room: str) -> None:
    res = client.get(f"/m/{room}")
    assert res.status_code == 200 and "text/html" in res.headers["content-type"]
    assert (
        res.text == client.get("/").text
    )  # same page: the code is read from the address


def test_a_link_to_a_meeting_that_does_not_exist_still_loads_the_page(
    client: TestClient,
) -> None:
    assert (
        client.get("/m/nonexistent").status_code == 200
    )  # the page reports "meeting not found"


@pytest.mark.parametrize("code", ["a b", "x" * 33, "a.b"])
def test_a_malformed_code_in_the_link_is_rejected(
    client: TestClient, code: str
) -> None:
    assert client.get(f"/m/{code}").status_code == 422
