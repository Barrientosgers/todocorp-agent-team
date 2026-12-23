"""Fixtures for hidden tests. Copied next to the hidden tests at grading time only."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event

from app.database import IN_MEMORY_URL
from app.main import create_app

Json = dict[str, Any]


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app(IN_MEMORY_URL)) as test_client:
        yield test_client


@pytest.fixture
def make_list(client: TestClient) -> Callable[..., Json]:
    def _make_list(name: str = "Hidden list") -> Json:
        response = client.post("/lists", json={"name": name})
        assert response.status_code == 201, response.text
        body: Json = response.json()
        return body

    return _make_list


@pytest.fixture
def make_task(client: TestClient, make_list: Callable[..., Json]) -> Callable[..., Json]:
    def _make_task(list_id: int | None = None, **fields: Any) -> Json:
        if list_id is None:
            list_id = make_list()["id"]
        response = client.post(
            "/tasks", json={"title": "Hidden task", "list_id": list_id, **fields}
        )
        assert response.status_code == 201, response.text
        body: Json = response.json()
        return body

    return _make_task


@pytest.fixture
def count_queries(client: TestClient) -> Callable[[], Any]:
    """Usage: `with count_queries() as queries: ...; assert len(queries) <= 2`."""
    engine: Engine = client.app.state.engine  # type: ignore[attr-defined]

    @contextmanager
    def _count() -> Iterator[list[str]]:
        statements: list[str] = []

        def record(conn: Any, cursor: Any, statement: str, *args: Any) -> None:
            statements.append(statement)

        event.listen(engine, "before_cursor_execute", record)
        try:
            yield statements
        finally:
            event.remove(engine, "before_cursor_execute", record)

    return _count
