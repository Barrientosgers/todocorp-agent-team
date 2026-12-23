from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_returns_only_that_lists_tasks_in_id_order(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    mine = make_list("Mine")
    other = make_list("Other")
    first = make_task(mine["id"], title="First")
    make_task(other["id"], title="Not mine")
    second = make_task(mine["id"], title="Second")

    response = client.get(f"/lists/{mine['id']}/tasks")
    assert response.status_code == 200
    assert [task["id"] for task in response.json()] == [first["id"], second["id"]]


def test_same_format_as_the_task_list(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    task_list = make_list()
    make_task(task_list["id"], description="Details")
    assert (
        client.get(f"/lists/{task_list['id']}/tasks").json()
        == client.get("/tasks", params={"list_id": task_list["id"]}).json()
    )


def test_empty_list_returns_empty_array(client: TestClient, make_list: Callable[..., Json]) -> None:
    response = client.get(f"/lists/{make_list()['id']}/tasks")
    assert response.status_code == 200
    assert response.json() == []


def test_missing_list_returns_404(client: TestClient) -> None:
    response = client.get("/lists/999/tasks")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "List 999 not found."}}
