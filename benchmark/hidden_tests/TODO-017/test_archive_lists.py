from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_new_lists_are_not_archived(client: TestClient, make_list: Callable[..., Json]) -> None:
    created = make_list()
    assert created["archived"] is False
    assert client.get("/lists").json()[0]["archived"] is False


def test_archive_and_unarchive(client: TestClient, make_list: Callable[..., Json]) -> None:
    created = make_list()
    archived = client.post(f"/lists/{created['id']}/archive")
    assert archived.status_code == 200
    assert archived.json()["archived"] is True
    assert client.get(f"/lists/{created['id']}").json()["archived"] is True
    restored = client.post(f"/lists/{created['id']}/unarchive")
    assert restored.status_code == 200
    assert restored.json()["archived"] is False


def test_archived_lists_are_hidden_unless_asked_for(
    client: TestClient, make_list: Callable[..., Json]
) -> None:
    kept = make_list("Kept")
    old = make_list("Old")
    client.post(f"/lists/{old['id']}/archive")
    assert [item["id"] for item in client.get("/lists").json()] == [kept["id"]]
    every = client.get("/lists", params={"include_archived": "true"}).json()
    assert [item["id"] for item in every] == [kept["id"], old["id"]]


def test_unknown_list_returns_404(client: TestClient) -> None:
    for action in ["archive", "unarchive"]:
        response = client.post(f"/lists/999/{action}")
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"


def test_cannot_add_or_move_tasks_into_an_archived_list(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    old = make_list("Old")
    other = make_list("Other")
    task = make_task(other["id"])
    client.post(f"/lists/{old['id']}/archive")
    expected = {"error": {"code": "conflict", "message": f"List {old['id']} is archived."}}

    created = client.post("/tasks", json={"title": "New", "list_id": old["id"]})
    assert created.status_code == 409
    assert created.json() == expected
    moved = client.patch(f"/tasks/{task['id']}", json={"list_id": old["id"]})
    assert moved.status_code == 409
    assert moved.json() == expected
