from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_create_task_returns_201_with_defaults(
    client: TestClient, make_list: Callable[..., Json]
) -> None:
    task_list = make_list()
    response = client.post("/tasks", json={"title": "Buy milk", "list_id": task_list["id"]})
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Buy milk"
    assert body["description"] == ""
    assert body["completed"] is False
    assert body["list_id"] == task_list["id"]


def test_create_task_in_missing_list_returns_404(client: TestClient) -> None:
    response = client.post("/tasks", json={"title": "Orphan", "list_id": 999})
    assert response.status_code == 404
    assert response.json()["error"]["message"] == "List 999 not found."


def test_create_task_rejects_an_empty_title(
    client: TestClient, make_list: Callable[..., Json]
) -> None:
    response = client.post("/tasks", json={"title": "", "list_id": make_list()["id"]})
    assert response.status_code == 422


def test_create_task_rejects_a_title_over_200_characters(
    client: TestClient, make_list: Callable[..., Json]
) -> None:
    response = client.post("/tasks", json={"title": "x" * 201, "list_id": make_list()["id"]})
    assert response.status_code == 422


def test_list_tasks_returns_all_tasks_in_id_order(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    first = make_task(title="One")
    second = make_task(title="Two")
    ids = [task["id"] for task in client.get("/tasks").json()]
    assert ids == [first["id"], second["id"]]


def test_list_tasks_filters_by_list(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    work = make_list("Work")
    home = make_list("Home")
    make_task(work["id"], title="Report")
    make_task(home["id"], title="Dishes")

    response = client.get("/tasks", params={"list_id": home["id"]})
    assert [task["title"] for task in response.json()] == ["Dishes"]


def test_list_tasks_filters_by_completed(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    task_list = make_list()
    make_task(task_list["id"], title="Open")
    make_task(task_list["id"], title="Closed", completed=True)

    done = client.get("/tasks", params={"completed": "true"}).json()
    open_ = client.get("/tasks", params={"completed": "false"}).json()
    assert [task["title"] for task in done] == ["Closed"]
    assert [task["title"] for task in open_] == ["Open"]


def test_get_task_returns_the_task(client: TestClient, make_task: Callable[..., Json]) -> None:
    created = make_task(title="Call the plumber")
    response = client.get(f"/tasks/{created['id']}")
    assert response.status_code == 200
    assert response.json()["title"] == "Call the plumber"


def test_get_missing_task_returns_404(client: TestClient) -> None:
    response = client.get("/tasks/999")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Task 999 not found."}}


def test_update_task_changes_only_the_sent_fields(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    created = make_task(title="Old title", description="Keep me")
    response = client.patch(f"/tasks/{created['id']}", json={"title": "New title"})
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "New title"
    assert body["description"] == "Keep me"


def test_update_task_can_mark_it_completed(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    created = make_task()
    response = client.patch(f"/tasks/{created['id']}", json={"completed": True})
    assert response.json()["completed"] is True


def test_update_task_can_move_it_to_another_list(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    created = make_task()
    other = make_list("Other")
    response = client.patch(f"/tasks/{created['id']}", json={"list_id": other["id"]})
    assert response.json()["list_id"] == other["id"]


def test_update_task_into_missing_list_returns_404(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    created = make_task()
    response = client.patch(f"/tasks/{created['id']}", json={"list_id": 999})
    assert response.status_code == 404


def test_update_missing_task_returns_404(client: TestClient) -> None:
    assert client.patch("/tasks/999", json={"title": "Nope"}).status_code == 404


def test_delete_task_returns_204(client: TestClient, make_task: Callable[..., Json]) -> None:
    created = make_task()
    assert client.delete(f"/tasks/{created['id']}").status_code == 204
    assert client.get(f"/tasks/{created['id']}").status_code == 404


def test_delete_missing_task_returns_404(client: TestClient) -> None:
    assert client.delete("/tasks/999").status_code == 404
