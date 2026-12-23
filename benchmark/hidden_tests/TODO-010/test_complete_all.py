from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_completes_every_open_task_and_counts_changes(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    task_list = make_list()
    make_task(task_list["id"], title="Open 1")
    make_task(task_list["id"], title="Open 2")
    make_task(task_list["id"], title="Done", completed=True)

    response = client.post(f"/lists/{task_list['id']}/complete-all")
    assert response.status_code == 200
    assert response.json() == {"list_id": task_list["id"], "completed": 2}
    tasks = client.get("/tasks", params={"list_id": task_list["id"]}).json()
    assert all(task["completed"] for task in tasks)


def test_second_call_changes_nothing(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    task_list = make_list()
    make_task(task_list["id"])
    client.post(f"/lists/{task_list['id']}/complete-all")
    response = client.post(f"/lists/{task_list['id']}/complete-all")
    assert response.json() == {"list_id": task_list["id"], "completed": 0}


def test_other_lists_are_not_changed(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    mine = make_list("Mine")
    other = make_list("Other")
    make_task(mine["id"])
    untouched = make_task(other["id"])
    client.post(f"/lists/{mine['id']}/complete-all")
    assert client.get(f"/tasks/{untouched['id']}").json()["completed"] is False


def test_missing_list_returns_404(client: TestClient) -> None:
    response = client.post("/lists/999/complete-all")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "List 999 not found."}}
