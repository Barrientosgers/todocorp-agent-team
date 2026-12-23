from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_a_completed_task_can_be_reopened(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    task = make_task(completed=True)
    response = client.patch(f"/tasks/{task['id']}", json={"completed": False})
    assert response.status_code == 200
    assert response.json()["completed"] is False
    assert client.get(f"/tasks/{task['id']}").json()["completed"] is False


def test_other_updates_keep_the_completed_state(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    task = make_task(completed=True)
    response = client.patch(f"/tasks/{task['id']}", json={"title": "Renamed"})
    assert response.json()["completed"] is True


def test_completing_still_works(client: TestClient, make_task: Callable[..., Json]) -> None:
    task = make_task()
    assert client.patch(f"/tasks/{task['id']}", json={"completed": True}).json()["completed"]
