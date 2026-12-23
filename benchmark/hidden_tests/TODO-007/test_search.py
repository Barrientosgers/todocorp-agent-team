from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


def _titles(client: TestClient, **params: Any) -> list[str]:
    return [task["title"] for task in client.get("/tasks", params=params).json()]


def test_search_ignores_case(client: TestClient, make_task: Callable[..., Json]) -> None:
    make_task(title="Buy milk")
    make_task(title="Walk the dog")
    assert _titles(client, q="MILK") == ["Buy milk"]


def test_search_ignores_case_of_accented_letters(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    make_task(title="ÉCLAIR order")
    make_task(title="Menu", description="crème brûlée")
    assert _titles(client, q="éclair") == ["ÉCLAIR order"]
    assert _titles(client, q="BRÛLÉE") == ["Menu"]


def test_search_matches_the_description(client: TestClient, make_task: Callable[..., Json]) -> None:
    make_task(title="Shopping", description="eggs and Milk")
    make_task(title="Other")
    assert _titles(client, q="milk") == ["Shopping"]


def test_search_results_keep_id_order(client: TestClient, make_task: Callable[..., Json]) -> None:
    make_task(title="Report draft")
    make_task(title="Unrelated")
    make_task(title="Final report")
    assert _titles(client, q="report") == ["Report draft", "Final report"]


def test_search_treats_special_characters_literally(
    client: TestClient, make_task: Callable[..., Json]
) -> None:
    make_task(title="Coupon 50% off")
    make_task(title="Coupon 500 off")
    assert _titles(client, q="50%") == ["Coupon 50% off"]


def test_search_combines_with_filters(
    client: TestClient, make_list: Callable[..., Json], make_task: Callable[..., Json]
) -> None:
    home = make_list("Home")
    work = make_list("Work")
    make_task(home["id"], title="Call mum")
    make_task(work["id"], title="Call client")
    make_task(work["id"], title="Call boss", completed=True)
    make_task(work["id"], title="Write report")
    assert _titles(client, q="call", list_id=work["id"], completed="false") == ["Call client"]


def test_empty_or_too_long_query_is_rejected(client: TestClient) -> None:
    for q in ["", "x" * 101]:
        response = client.get("/tasks", params={"q": q})
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "validation_error"
