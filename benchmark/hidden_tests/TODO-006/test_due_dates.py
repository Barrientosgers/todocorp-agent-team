from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]
PAST = "2000-01-01"
FUTURE = "2999-01-01"


def test_due_date_defaults_to_null(make_task: Callable[..., Json]) -> None:
    assert make_task()["due_date"] is None


def test_create_and_update_due_date(client: TestClient, make_task: Callable[..., Json]) -> None:
    task = make_task(due_date="2030-05-01")
    assert task["due_date"] == "2030-05-01"
    response = client.patch(f"/tasks/{task['id']}", json={"due_date": "2031-06-02"})
    assert response.status_code == 200
    assert client.get(f"/tasks/{task['id']}").json()["due_date"] == "2031-06-02"


def test_invalid_due_date_is_rejected(client: TestClient, make_list: Callable[..., Json]) -> None:
    payload = {"title": "x", "list_id": make_list()["id"], "due_date": "2030-13-01"}
    response = client.post("/tasks", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def _setup(make_list: Callable[..., Json], make_task: Callable[..., Json]) -> dict[str, int]:
    task_list = make_list()
    return {
        "overdue": make_task(task_list["id"], title="Late", due_date=PAST)["id"],
        "done_late": make_task(task_list["id"], title="Done", due_date=PAST, completed=True)["id"],
        "future": make_task(task_list["id"], title="Later", due_date=FUTURE)["id"],
        "no_date": make_task(task_list["id"], title="Whenever")["id"],
        "list_id": task_list["id"],
    }


def test_overdue_true_returns_only_open_tasks_past_their_date(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    ids = _setup(make_list, make_task)
    response = client.get("/tasks", params={"overdue": "true"})
    assert [task["id"] for task in response.json()] == [ids["overdue"]]


def test_overdue_false_returns_everything_else(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    ids = _setup(make_list, make_task)
    response = client.get("/tasks", params={"overdue": "false"})
    assert [task["id"] for task in response.json()] == [
        ids["done_late"],
        ids["future"],
        ids["no_date"],
    ]


def test_overdue_combines_with_list_filter(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    ids = _setup(make_list, make_task)
    other = make_list("Other")
    make_task(other["id"], title="Other late", due_date=PAST)
    response = client.get("/tasks", params={"overdue": "true", "list_id": ids["list_id"]})
    assert [task["id"] for task in response.json()] == [ids["overdue"]]
