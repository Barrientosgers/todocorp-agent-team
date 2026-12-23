from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_limit_and_offset_pick_a_page(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    task_list = make_list()
    ids = [make_task(task_list["id"], title=f"Task {n}")["id"] for n in range(5)]
    response = client.get("/tasks", params={"limit": 2, "offset": 1})
    assert response.status_code == 200
    assert [task["id"] for task in response.json()] == ids[1:3]
    assert response.headers["X-Total-Count"] == "5"


def test_default_limit_is_50(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    task_list = make_list()
    for n in range(55):
        make_task(task_list["id"], title=f"Task {n}")
    response = client.get("/tasks")
    assert len(response.json()) == 50
    assert response.headers["X-Total-Count"] == "55"


def test_total_counts_only_matching_tasks(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    home = make_list("Home")
    work = make_list("Work")
    for n in range(3):
        make_task(home["id"], title=f"Home {n}")
    make_task(work["id"], title="Work 0")
    response = client.get("/tasks", params={"list_id": home["id"], "limit": 1})
    assert [task["title"] for task in response.json()] == ["Home 0"]
    assert response.headers["X-Total-Count"] == "3"


def test_offset_past_the_end_returns_empty_page(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    make_task()
    response = client.get("/tasks", params={"offset": 10})
    assert response.json() == []
    assert response.headers["X-Total-Count"] == "1"


def test_out_of_range_values_are_rejected(client: TestClient) -> None:
    for params in [{"limit": 0}, {"limit": 101}, {"offset": -1}]:
        response = client.get("/tasks", params=params)
        assert response.status_code == 422, params
        assert response.json()["error"]["code"] == "validation_error"
