from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def _make(make_list: Callable[..., Json], make_task: Callable[..., Json]) -> list[int]:
    task_list = make_list()
    titles = ["banana", "apple", "cherry", "apple"]
    return [make_task(task_list["id"], title=title)["id"] for title in titles]


def _ids(client: TestClient, **params: Any) -> list[int]:
    response = client.get("/tasks", params=params)
    assert response.status_code == 200, response.text
    return [task["id"] for task in response.json()]


def test_sort_by_title_ascending_breaks_ties_by_id(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    banana, apple1, cherry, apple2 = _make(make_list, make_task)
    assert _ids(client, sort="title") == [apple1, apple2, banana, cherry]


def test_sort_by_title_descending_breaks_ties_by_id(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    banana, apple1, cherry, apple2 = _make(make_list, make_task)
    assert _ids(client, sort="-title") == [cherry, banana, apple1, apple2]


def test_sort_by_created_at_both_ways(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    ids = _make(make_list, make_task)
    assert _ids(client, sort="created_at") == ids
    assert _ids(client, sort="-created_at") == list(reversed(ids))


def test_default_order_is_by_id(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    ids = _make(make_list, make_task)
    assert _ids(client) == ids


def test_unknown_sort_is_rejected(client: TestClient) -> None:
    response = client.get("/tasks", params={"sort": "priority"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
