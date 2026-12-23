"""Shared fixtures: every test gets a fresh app backed by an in-memory database."""

from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.database import IN_MEMORY_URL
from app.main import create_app

Json = dict[str, Any]


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app(IN_MEMORY_URL)) as test_client:
        yield test_client


@pytest.fixture
def make_list(client: TestClient) -> Callable[..., Json]:
    def _make_list(name: str = "Groceries") -> Json:
        response = client.post("/lists", json={"name": name})
        assert response.status_code == 201
        body: Json = response.json()
        return body

    return _make_list


@pytest.fixture
def make_task(client: TestClient, make_list: Callable[..., Json]) -> Callable[..., Json]:
    def _make_task(list_id: int | None = None, **fields: Any) -> Json:
        if list_id is None:
            list_id = make_list()["id"]
        payload = {"title": "Buy milk", "list_id": list_id, **fields}
        response = client.post("/tasks", json=payload)
        assert response.status_code == 201
        body: Json = response.json()
        return body

    return _make_task
