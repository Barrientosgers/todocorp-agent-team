from collections.abc import Callable
from datetime import datetime
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_open_task_has_null_completed_at(make_task: Callable[..., Json]) -> None:
    assert make_task()["completed_at"] is None


def test_task_created_completed_has_a_timestamp(make_task: Callable[..., Json]) -> None:
    value = make_task(completed=True)["completed_at"]
    assert isinstance(value, str)
    datetime.fromisoformat(value)


def test_completing_a_task_sets_the_timestamp(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    task = make_task()
    body = client.patch(f"/tasks/{task['id']}", json={"completed": True}).json()
    assert body["completed_at"] is not None
    datetime.fromisoformat(body["completed_at"])
    assert client.get(f"/tasks/{task['id']}").json()["completed_at"] == body["completed_at"]


def test_completing_again_keeps_the_first_timestamp(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    task = make_task()
    first = client.patch(f"/tasks/{task['id']}", json={"completed": True}).json()["completed_at"]
    second = client.patch(f"/tasks/{task['id']}", json={"completed": True}).json()["completed_at"]
    assert first == second


def test_other_updates_do_not_set_it(client: TestClient, make_task: Callable[..., Json]) -> None:
    task = make_task()
    body = client.patch(f"/tasks/{task['id']}", json={"title": "Renamed"}).json()
    assert body["completed_at"] is None
