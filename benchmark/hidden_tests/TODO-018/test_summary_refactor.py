from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def test_summary_has_a_typed_response_model(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()
    response = spec["paths"]["/lists/{list_id}/summary"]["get"]["responses"]["200"]
    schema = response["content"]["application/json"]["schema"]
    assert schema.get("$ref", "").endswith("/ListSummary"), schema


def test_empty_list_summary_is_unchanged(
    client: TestClient, make_list: Callable[..., Json]
) -> None:
    created = make_list()
    assert client.get(f"/lists/{created['id']}/summary").json() == {
        "list_id": created["id"],
        "total": 0,
        "completed": 0,
        "open": 0,
        "percent_complete": 0.0,
        "oldest_open_task": None,
        "status": "empty",
    }


def test_in_progress_summary_is_unchanged(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    created = make_list()
    first = make_task(created["id"], title="First")
    make_task(created["id"], title="Second")
    make_task(created["id"], title="Done", completed=True)
    assert client.get(f"/lists/{created['id']}/summary").json() == {
        "list_id": created["id"],
        "total": 3,
        "completed": 1,
        "open": 2,
        "percent_complete": 33.3,
        "oldest_open_task": {"id": first["id"], "title": "First"},
        "status": "in_progress",
    }


def test_done_and_not_started_summaries_are_unchanged(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    done = make_list("Done")
    make_task(done["id"], completed=True)
    make_task(done["id"], completed=True)
    fresh = make_list("Fresh")
    only = make_task(fresh["id"], title="Only")
    done_body = client.get(f"/lists/{done['id']}/summary").json()
    assert (done_body["status"], done_body["percent_complete"]) == ("done", 100.0)
    assert done_body["oldest_open_task"] is None
    fresh_body = client.get(f"/lists/{fresh['id']}/summary").json()
    assert (fresh_body["status"], fresh_body["percent_complete"]) == ("not_started", 0.0)
    assert fresh_body["oldest_open_task"] == {"id": only["id"], "title": "Only"}


def test_missing_list_still_returns_404(client: TestClient) -> None:
    response = client.get("/lists/999/summary")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "List 999 not found."}}


def test_no_more_queries_than_before(
    client: TestClient,
    make_list: Callable[..., Json],
    make_task: Callable[..., Json],
    count_queries: Callable[[], Any],
) -> None:
    created = make_list()
    for n in range(5):
        make_task(created["id"], title=f"Task {n}", completed=n % 2 == 0)
    with count_queries() as queries:
        client.get(f"/lists/{created['id']}/summary")
    assert len(queries) <= 2, queries


def test_reports_module_is_cleaned_up() -> None:
    source = Path("app/reports.py").read_text()
    assert "noqa" not in source
    assert "== True" not in source and "== False" not in source
