from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_missing_field_is_named(client: TestClient) -> None:
    response = client.post("/lists", json={})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["message"] == "name: Field required"


def test_too_long_field_is_named(client: TestClient) -> None:
    response = client.post("/lists", json={"name": "x" * 101})
    assert response.status_code == 422
    assert response.json()["error"]["message"] == "name: String should have at most 100 characters"


def test_query_parameter_is_named_without_prefix(client: TestClient) -> None:
    response = client.get("/tasks", params={"completed": "maybe"})
    assert response.status_code == 422
    message = response.json()["error"]["message"]
    assert message == "completed: Input should be a valid boolean, unable to interpret input"


def test_first_failing_field_is_used_and_details_stay(
    client: TestClient, make_list: Callable[..., Json]
) -> None:
    response = client.post("/tasks", json={"title": ""})
    body = response.json()["error"]
    assert body["message"] == "title: String should have at least 1 character"
    assert isinstance(body["details"], list)
    assert len(body["details"]) == 2
