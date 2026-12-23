from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_create_list_returns_201_and_the_list(client: TestClient) -> None:
    response = client.post("/lists", json={"name": "Work"})
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Work"
    assert isinstance(body["id"], int)
    assert "created_at" in body


def test_create_list_rejects_an_empty_name(client: TestClient) -> None:
    response = client.post("/lists", json={"name": ""})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_create_list_rejects_a_missing_name(client: TestClient) -> None:
    response = client.post("/lists", json={})
    assert response.status_code == 422


def test_list_lists_is_empty_at_first(client: TestClient) -> None:
    response = client.get("/lists")
    assert response.status_code == 200
    assert response.json() == []


def test_list_lists_includes_task_counts(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    work = make_list("Work")
    home = make_list("Home")
    make_task(work["id"], title="Write report")
    make_task(work["id"], title="Send invoice", completed=True)

    response = client.get("/lists")
    assert response.status_code == 200
    by_name = {item["name"]: item for item in response.json()}
    assert by_name["Work"]["task_count"] == 2
    assert by_name["Work"]["open_count"] == 1
    assert by_name["Home"]["task_count"] == 0
    assert by_name["Home"]["id"] == home["id"]


def test_list_lists_is_ordered_by_id(client: TestClient, make_list: Callable[..., Json]) -> None:
    first = make_list("B list")
    second = make_list("A list")
    ids = [item["id"] for item in client.get("/lists").json()]
    assert ids == [first["id"], second["id"]]


def test_get_list_returns_the_list(client: TestClient, make_list: Callable[..., Json]) -> None:
    created = make_list("Errands")
    response = client.get(f"/lists/{created['id']}")
    assert response.status_code == 200
    assert response.json()["name"] == "Errands"


def test_get_missing_list_returns_404(client: TestClient) -> None:
    response = client.get("/lists/999")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "List 999 not found."}}


def test_rename_list_returns_and_keeps_the_new_name(
    client: TestClient, make_list: Callable[..., Json]
) -> None:
    created = make_list("Old name")
    response = client.patch(f"/lists/{created['id']}", json={"name": "New name"})
    assert response.status_code == 200
    assert response.json()["name"] == "New name"
    assert client.get(f"/lists/{created['id']}").json()["name"] == "New name"


def test_rename_missing_list_returns_404(client: TestClient) -> None:
    response = client.patch("/lists/999", json={"name": "Anything"})
    assert response.status_code == 404
    assert response.json()["error"]["message"] == "List 999 not found."


def test_rename_list_to_an_empty_name_returns_422(
    client: TestClient, make_list: Callable[..., Json]
) -> None:
    created = make_list()
    response = client.patch(f"/lists/{created['id']}", json={"name": ""})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_delete_list_returns_204(client: TestClient, make_list: Callable[..., Json]) -> None:
    created = make_list()
    response = client.delete(f"/lists/{created['id']}")
    assert response.status_code == 204
    assert client.get(f"/lists/{created['id']}").status_code == 404


def test_delete_missing_list_returns_404(client: TestClient) -> None:
    assert client.delete("/lists/999").status_code == 404


def test_summary_of_an_empty_list(client: TestClient, make_list: Callable[..., Json]) -> None:
    created = make_list()
    response = client.get(f"/lists/{created['id']}/summary")
    assert response.status_code == 200
    assert response.json() == {
        "list_id": created["id"],
        "total": 0,
        "completed": 0,
        "open": 0,
        "percent_complete": 0.0,
        "oldest_open_task": None,
        "status": "empty",
    }


def test_summary_counts_tasks_and_finds_the_oldest_open_task(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    created = make_list()
    first = make_task(created["id"], title="First")
    make_task(created["id"], title="Second")
    make_task(created["id"], title="Done", completed=True)

    body = client.get(f"/lists/{created['id']}/summary").json()
    assert body["total"] == 3
    assert body["completed"] == 1
    assert body["open"] == 2
    assert body["percent_complete"] == 33.3
    assert body["oldest_open_task"] == {"id": first["id"], "title": "First"}
    assert body["status"] == "in_progress"


def test_summary_status_done_and_not_started(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    done_list = make_list("Done")
    make_task(done_list["id"], completed=True)
    fresh_list = make_list("Fresh")
    make_task(fresh_list["id"])

    assert client.get(f"/lists/{done_list['id']}/summary").json()["status"] == "done"
    assert client.get(f"/lists/{fresh_list['id']}/summary").json()["status"] == "not_started"


def test_summary_of_missing_list_returns_404(client: TestClient) -> None:
    assert client.get("/lists/999/summary").status_code == 404
