from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def _tag(client: TestClient, name: str) -> Json:
    response = client.post("/tags", json={"name": name})
    assert response.status_code == 201, response.text
    body: Json = response.json()
    return body


def test_create_and_list_tags_by_name(client: TestClient) -> None:
    urgent = _tag(client, "urgent")
    assert set(urgent) == {"id", "name"}
    _tag(client, "phone")
    assert [tag["name"] for tag in client.get("/tags").json()] == ["phone", "urgent"]


def test_duplicate_and_invalid_tag_names(client: TestClient) -> None:
    _tag(client, "urgent")
    duplicate = client.post("/tags", json={"name": "urgent"})
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "conflict"
    for name in ["", "x" * 31]:
        assert client.post("/tags", json={"name": name}).status_code == 422


def test_new_tasks_have_no_tags(client: TestClient, make_task: Callable[..., Json]) -> None:
    assert make_task()["tags"] == []
    assert client.get("/tasks").json()[0]["tags"] == []


def test_attach_tags_shows_them_sorted_and_is_idempotent(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    task = make_task()
    phone = _tag(client, "phone")
    calls = _tag(client, "calls")
    for tag in [phone, calls, phone]:
        response = client.post(f"/tasks/{task['id']}/tags", json={"tag_id": tag["id"]})
        assert response.status_code == 204
    assert client.get(f"/tasks/{task['id']}").json()["tags"] == ["calls", "phone"]


def test_detach_tag_and_detach_again(client: TestClient, make_task: Callable[..., Json]) -> None:
    task = make_task()
    phone = _tag(client, "phone")
    client.post(f"/tasks/{task['id']}/tags", json={"tag_id": phone["id"]})
    for _ in range(2):
        response = client.delete(f"/tasks/{task['id']}/tags/{phone['id']}")
        assert response.status_code == 204
    assert client.get(f"/tasks/{task['id']}").json()["tags"] == []


def test_unknown_task_or_tag_returns_404(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    task = make_task()
    tag = _tag(client, "urgent")
    responses = [
        client.post("/tasks/999/tags", json={"tag_id": tag["id"]}),
        client.post(f"/tasks/{task['id']}/tags", json={"tag_id": 999}),
        client.delete(f"/tasks/999/tags/{tag['id']}"),
        client.delete(f"/tasks/{task['id']}/tags/999"),
    ]
    for response in responses:
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"


def test_filter_tasks_by_tag_with_other_filters(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    home = make_list("Home")
    work = make_list("Work")
    urgent = _tag(client, "urgent")
    tagged_home = make_task(home["id"], title="Fix sink")
    tagged_work = make_task(work["id"], title="Ship release")
    make_task(work["id"], title="Not urgent")
    for task in [tagged_home, tagged_work]:
        client.post(f"/tasks/{task['id']}/tags", json={"tag_id": urgent["id"]})

    all_urgent = client.get("/tasks", params={"tag": "urgent"}).json()
    assert [t["title"] for t in all_urgent] == ["Fix sink", "Ship release"]
    work_urgent = client.get("/tasks", params={"tag": "urgent", "list_id": work["id"]}).json()
    assert [t["title"] for t in work_urgent] == ["Ship release"]
    assert client.get("/tasks", params={"tag": "nope"}).json() == []
