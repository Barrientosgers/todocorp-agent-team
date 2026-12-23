from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_deleting_a_list_removes_its_tasks(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    doomed = make_list("Moving house")
    task = make_task(doomed["id"], title="Pack boxes")
    make_task(doomed["id"], title="Book van")

    assert client.delete(f"/lists/{doomed['id']}").status_code == 204
    assert client.get("/tasks").json() == []
    assert client.get("/tasks", params={"list_id": doomed["id"]}).json() == []
    assert client.get(f"/tasks/{task['id']}").status_code == 404


def test_other_lists_keep_their_tasks(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    doomed = make_list("Old")
    kept = make_list("Kept")
    make_task(doomed["id"], title="Gone")
    survivor = make_task(kept["id"], title="Still here")

    client.delete(f"/lists/{doomed['id']}")
    assert [t["id"] for t in client.get("/tasks").json()] == [survivor["id"]]
    assert client.get(f"/lists/{kept['id']}").status_code == 200
