from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_new_task_defaults_to_medium(make_task: Callable[..., Json]) -> None:
    assert make_task()["priority"] == "medium"


def test_create_task_with_priority(make_task: Callable[..., Json]) -> None:
    assert make_task(priority="high")["priority"] == "high"


def test_update_priority(client: TestClient, make_task: Callable[..., Json]) -> None:
    task = make_task()
    response = client.patch(f"/tasks/{task['id']}", json={"priority": "low"})
    assert response.status_code == 200
    assert response.json()["priority"] == "low"
    assert client.get(f"/tasks/{task['id']}").json()["priority"] == "low"


def test_update_other_field_keeps_priority(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    task = make_task(priority="high")
    response = client.patch(f"/tasks/{task['id']}", json={"title": "Renamed"})
    assert response.json()["priority"] == "high"


def test_invalid_priority_on_create_is_rejected(
    client: TestClient, make_list: Callable[..., Json]
) -> None:
    payload = {"title": "x", "list_id": make_list()["id"], "priority": "urgent"}
    response = client.post("/tasks", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_invalid_priority_on_update_is_rejected(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    task = make_task()
    response = client.patch(f"/tasks/{task['id']}", json={"priority": "urgent"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_priority_is_in_the_task_list(client: TestClient, make_task: Callable[..., Json]) -> None:
    make_task(priority="low")
    assert [task["priority"] for task in client.get("/tasks").json()] == ["low"]
