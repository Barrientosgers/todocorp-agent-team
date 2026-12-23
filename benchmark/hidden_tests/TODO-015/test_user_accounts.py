from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

Json = dict[str, Any]
# Made-up test passwords, not real secrets.
PASSWORD = "correct-horse-42"  # pragma: allowlist secret
SHORT_PASSWORD = "short"  # pragma: allowlist secret
WRONG_PASSWORD = "wrong-password"  # pragma: allowlist secret


def _register(client: TestClient, username: str = "test_user", password: str = PASSWORD) -> Json:
    response = client.post("/users", json={"username": username, "password": password})
    assert response.status_code == 201, response.text
    body: Json = response.json()
    return body


def _login(client: TestClient, username: str = "test_user", password: str = PASSWORD) -> Any:
    return client.post("/auth/login", json={"username": username, "password": password})


def test_register_returns_the_user_without_the_password(client: TestClient) -> None:
    body = _register(client)
    assert set(body) == {"id", "username"}
    assert body["username"] == "test_user"


def test_invalid_usernames_and_passwords_are_rejected(client: TestClient) -> None:
    bad = [
        {"username": "ab", "password": PASSWORD},
        {"username": "x" * 31, "password": PASSWORD},
        {"username": "has space", "password": PASSWORD},
        {"username": "dash-name", "password": PASSWORD},
        {"username": "good_name", "password": SHORT_PASSWORD},
    ]
    for payload in bad:
        response = client.post("/users", json=payload)
        assert response.status_code == 422, payload
        assert response.json()["error"]["code"] == "validation_error"


def test_taken_username_returns_409(client: TestClient) -> None:
    _register(client)
    response = client.post("/users", json={"username": "test_user", "password": PASSWORD})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_login_returns_a_bearer_token(client: TestClient) -> None:
    _register(client)
    response = _login(client)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str) and body["access_token"]


def test_wrong_password_and_unknown_user_get_the_same_401(client: TestClient) -> None:
    _register(client)
    expected = {"error": {"code": "unauthorized", "message": "Invalid username or password."}}
    for response in [_login(client, password=WRONG_PASSWORD), _login(client, "nobody")]:
        assert response.status_code == 401
        assert response.json() == expected


def test_me_returns_the_signed_in_user(client: TestClient) -> None:
    user = _register(client)
    token = _login(client).json()["access_token"]
    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json() == user


def test_me_without_a_valid_token_is_401(client: TestClient) -> None:
    _register(client)
    for headers in [{}, {"Authorization": "Bearer not-a-real-token"}, {"Authorization": "Basic x"}]:
        response = client.get("/users/me", headers=headers)
        assert response.status_code == 401, headers
        assert response.json()["error"]["code"] == "unauthorized"


def test_password_is_not_stored_in_plain_text(client: TestClient) -> None:
    _register(client)
    engine: Engine = client.app.state.engine  # type: ignore[attr-defined]
    with engine.connect() as conn:
        tables = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).all()
        for (table,) in tables:
            for row in conn.execute(text(f'SELECT * FROM "{table}"')).all():
                assert PASSWORD not in repr(tuple(row)), f"plain password found in {table}"


def test_existing_endpoints_need_no_login(client: TestClient) -> None:
    assert client.get("/lists").status_code == 200
    assert client.post("/lists", json={"name": "Open"}).status_code == 201
