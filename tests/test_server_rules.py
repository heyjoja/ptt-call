"""Server: the rules of a meeting (turn limit, claim window) are chosen when it is created (ADR 0021)."""

import pytest
from starlette.testclient import TestClient


def snapshot_limits(client: TestClient, code: str) -> dict[str, float]:
    with client.websocket_connect(f"/ws/{code}?user=ana") as ws:
        return dict(ws.receive_json()["limits"])


def test_a_meeting_is_created_with_the_chosen_rules(client: TestClient) -> None:
    code = client.post("/meetings", json={"turn_limit": 30, "claim_limit": 5}).json()[
        "code"
    ]
    assert snapshot_limits(client, code) == {"turn": 30, "claim": 5}


def test_missing_rules_use_the_server_defaults_and_a_partial_body_works(
    client: TestClient,
) -> None:
    plain = client.post("/meetings").json()["code"]
    assert snapshot_limits(client, plain) == {"turn": 60, "claim": 7}
    partial = client.post("/meetings", json={"turn_limit": 45}).json()["code"]
    assert snapshot_limits(client, partial) == {"turn": 45, "claim": 7}


@pytest.mark.parametrize(
    "rules",
    [
        {"turn_limit": 1},
        {"turn_limit": 99999},
        {"claim_limit": 0},
        {"claim_limit": 500},
        {"turn_limit": "soon"},
    ],
)
def test_silly_rules_are_refused_and_no_meeting_is_made(
    client: TestClient, rules: dict[str, object]
) -> None:
    assert client.post("/meetings", json=rules).status_code == 422
