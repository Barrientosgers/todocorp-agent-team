from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]
BLANK_NAMES = ["   ", "\t", " \n "]


def test_blank_names_are_rejected_on_create(client: TestClient) -> None:
    for name in BLANK_NAMES:
        response = client.post("/lists", json={"name": name})
        assert response.status_code == 422, repr(name)
        assert response.json()["error"]["code"] == "validation_error"


def test_blank_names_are_rejected_on_rename(
    client: TestClient, make_list: Callable[..., Json]
) -> None:
    task_list = make_list("Keep me")
    for name in BLANK_NAMES:
        response = client.patch(f"/lists/{task_list['id']}", json={"name": name})
        assert response.status_code == 422, repr(name)
    assert client.get(f"/lists/{task_list['id']}").json()["name"] == "Keep me"


def test_normal_names_still_work(client: TestClient, make_list: Callable[..., Json]) -> None:
    assert make_list("My list")["name"] == "My list"
    task_list = make_list("x")
    response = client.patch(f"/lists/{task_list['id']}", json={"name": "Renamed list"})
    assert response.status_code == 200
