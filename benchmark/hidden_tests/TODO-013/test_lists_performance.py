from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def _fill(make_list: Callable[..., Json], make_task: Callable[..., Json], lists: int) -> None:
    for n in range(lists):
        task_list = make_list(f"List {n}")
        make_task(task_list["id"], title="Open")
        make_task(task_list["id"], title="Done", completed=True)
    make_list("Empty")


def test_query_count_does_not_grow_with_the_number_of_lists(
    client: TestClient,
    make_list: Callable[..., Json],
    make_task: Callable[..., Json],
    count_queries: Callable[[], Any],
) -> None:
    _fill(make_list, make_task, lists=20)
    with count_queries() as queries:
        response = client.get("/lists")
    assert response.status_code == 200
    assert len(queries) <= 3, f"{len(queries)} queries for 21 lists"


def test_counts_stay_correct(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    _fill(make_list, make_task, lists=3)
    body = client.get("/lists").json()
    assert [item["name"] for item in body] == ["List 0", "List 1", "List 2", "Empty"]
    for item in body[:3]:
        assert (item["task_count"], item["open_count"]) == (2, 1)
    assert (body[3]["task_count"], body[3]["open_count"]) == (0, 0)
    assert set(body[0]) >= {"id", "name", "created_at", "task_count", "open_count"}
