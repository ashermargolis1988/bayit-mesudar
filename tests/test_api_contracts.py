import os
from http.cookies import SimpleCookie

import pytest
from fastapi.testclient import TestClient

from app.api.auth import COOKIE_NAME
from app.main import app
from app.services import auth

pytestmark = pytest.mark.api


@pytest.fixture
def clients():
    base_url = os.getenv("BAYIT_TEST_BASE_URL", "https://testserver")
    with TestClient(app, base_url=base_url) as first, TestClient(app, base_url=base_url) as second:
        yield first, second


def register(client, label, password="a long test password"):
    payload = {
        "name": label,
        "email": f"{label.lower()}@example.com",
        "password": password,
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201, response.text
    return payload, response


def assert_session_cookie(response, *, max_age):
    cookie = SimpleCookie(response.headers["set-cookie"])[COOKIE_NAME]
    assert cookie["httponly"]
    assert cookie["path"] == "/"
    assert cookie["samesite"].lower() == "lax"
    assert bool(cookie["secure"]) == (
        response.request.url.scheme == "https" or os.getenv("BAYIT_SECURE_COOKIES") == "1"
    )
    assert int(cookie["max-age"]) == max_age
    if cookie.value:
        assert cookie.value not in response.text


def test_auth_response_contract(clients, monkeypatch):
    client, anonymous = clients
    monkeypatch.setattr(auth, "time", lambda: 100)
    assert anonymous.get("/health").json() == {"status": "ok"}
    assert anonymous.get("/api/auth/me").status_code == 401

    payload, created = register(client, "Test", password="stonewax")
    user = created.json()
    assert set(user) == {"id", "name", "email", "created_at", "disabled_at"}
    assert created.headers["content-type"] == "application/json"
    assert_session_cookie(created, max_age=auth.SESSION_SECONDS)
    assert client.get("/api/auth/me").json() == user

    duplicate = anonymous.post("/api/auth/register", json={**payload, "email": payload["email"].upper()})
    assert duplicate.status_code == 409
    invalid = anonymous.post("/api/auth/register", json={**payload, "password": "seagull"})
    assert invalid.status_code == 422
    assert "seagull" not in invalid.text
    assert all(set(error) == {"loc", "type"} for error in invalid.json()["detail"])
    failures = [
        anonymous.post("/api/auth/login", json={"email": email, "password": "wrong"})
        for email in (payload["email"], "missing@example.com")
    ]
    assert [response.status_code for response in failures] == [401, 401]
    assert failures[0].json() == failures[1].json()

    logout = client.post("/api/auth/logout")
    assert logout.status_code == 204
    assert not logout.content
    assert_session_cookie(logout, max_age=0)
    assert client.get("/api/auth/me").status_code == 401
    login = client.post("/api/auth/login", json={key: payload[key] for key in ("email", "password")})
    assert login.status_code == 200
    assert login.json() == user
    assert_session_cookie(login, max_age=auth.SESSION_SECONDS)
    monkeypatch.setattr(auth, "time", lambda: 100 + auth.SESSION_SECONDS)
    for path in ("/api/auth/me", "/api/users", "/api/tasks"):
        assert client.get(path).status_code == 401


def test_shared_assignment_response_contract(clients):
    first, second = clients
    _, alice = register(first, "Alice")
    _, bob = register(second, "Bob")
    alice_id, bob_id = alice.json()["id"], bob.json()["id"]
    people = second.get("/api/users")
    assert people.status_code == 200
    assert people.json() == [{"id": alice_id, "name": "Alice"}, {"id": bob_id, "name": "Bob"}]

    created = first.post("/api/tasks", json={"title": "Shared task", "assignee_id": bob_id})
    assert created.status_code == 201
    task = created.json()
    assert set(task) == {
        "id", "title", "assignee_id", "assignee", "due_date", "frequency",
        "notes", "status", "created_at", "completed_at",
    }
    assert task["assignee"] == {"id": bob_id, "name": "Bob"}
    assert task in second.get("/api/tasks").json()

    path = f"/api/tasks/{task['id']}"
    assert second.patch(path, json={"assignee_id": 999999}).status_code == 422
    edited = second.patch(path, json={"assignee_id": None})
    assert edited.status_code == 200
    assert edited.json()["assignee_id"] is None
    assert edited.json()["assignee"] is None
    deleted = first.delete(path)
    assert deleted.status_code == 204
    assert not deleted.content
    assert first.delete(path).status_code == 404


def test_openapi_contract(clients):
    client, _ = clients
    spec = client.get("/openapi.json").json()
    paths = spec["paths"]
    schemas = spec["components"]["schemas"]
    protected = {
        "/api/tasks": ("get", "post"),
        "/api/tasks/{task_id}": ("patch", "delete"),
        "/api/users": ("get",),
        "/api/auth/me": ("get",),
    }
    for path, methods in protected.items():
        for method in methods:
            assert paths[path][method]["security"] == [{"APIKeyCookie": []}]
    for path, method in (("/health", "get"), ("/api/auth/register", "post"), ("/api/auth/login", "post")):
        assert not paths[path][method].get("security")
    scheme = spec["components"]["securitySchemes"]["APIKeyCookie"]
    assert (scheme["in"], scheme["name"]) == ("cookie", COOKIE_NAME)
    assert set(schemas["User"]["properties"]) == {"id", "name", "email", "created_at", "disabled_at"}
    assert set(schemas["UserSummary"]["properties"]) == {"id", "name"}
    assert "assignee_id" in schemas["TaskCreate"]["properties"]
    expected_responses = {
        ("/api/auth/register", "post"): {"201", "409", "422"},
        ("/api/auth/login", "post"): {"200", "401", "422"},
        ("/api/auth/me", "get"): {"200", "401"},
        ("/api/tasks/{task_id}", "patch"): {"200", "400", "401", "404", "422"},
        ("/api/tasks/{task_id}", "delete"): {"204", "401", "404", "422"},
    }
    for (path, method), codes in expected_responses.items():
        assert set(paths[path][method]["responses"]) == codes
    auth_error = paths["/api/auth/register"]["post"]["responses"]["422"]
    assert auth_error["content"]["application/json"]["schema"]["$ref"].endswith("/AuthValidationResponse")
    assert set(schemas["FieldError"]["properties"]) == {"loc", "type"}
