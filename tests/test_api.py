from fastapi.testclient import TestClient

from app.main import app


def sign_in(client: TestClient, email: str = "user@example.com") -> None:
    response = client.post("/api/auth/register", json={
        "email": email, "password": "a long test password", "name": "Test",
    })
    assert response.status_code == 201


def test_health() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


def test_create_and_list_task() -> None:
    with TestClient(app) as client:
        sign_in(client)
        created = client.post(
            "/api/tasks",
            json={"title": "בדיקת משימה", "frequency": "once"},
        )
        assert created.status_code == 201
        task_id = created.json()["id"]
        listed = client.get("/api/tasks")
        assert any(task["id"] == task_id for task in listed.json())


def test_update_task_fields() -> None:
    with TestClient(app) as client:
        sign_in(client)
        created = client.post(
            "/api/tasks",
            json={"title": "משימה ישנה", "frequency": "once"},
        )
        task_id = created.json()["id"]

        updated = client.patch(
            f"/api/tasks/{task_id}",
            json={
                "title": "משימה מעודכנת",
                "assignee_id": client.get("/api/auth/me").json()["id"],
                "due_date": "2026-11-20",
                "frequency": "weekly",
            },
        )

        assert updated.status_code == 200
        expected_fields = {
            "title": "משימה מעודכנת",
            "assignee": {"id": client.get("/api/auth/me").json()["id"], "name": "Test"},
            "due_date": "2026-11-20",
            "frequency": "weekly",
        }
        assert {
            key: updated.json()[key] for key in expected_fields
        } == expected_fields

        listed_task = next(
            task for task in client.get("/api/tasks").json() if task["id"] == task_id
        )
        assert listed_task["title"] == "משימה מעודכנת"
        assert listed_task["assignee"] == expected_fields["assignee"]
        assert listed_task["due_date"] == "2026-11-20"
        assert listed_task["frequency"] == "weekly"


def test_update_missing_task_returns_not_found() -> None:
    with TestClient(app) as client:
        sign_in(client)
        response = client.patch("/api/tasks/999999", json={"title": "לא קיימת"})

        assert response.status_code == 404
        assert response.json()["detail"] == "המשימה לא נמצאה"


def test_update_task_rejects_invalid_frequency() -> None:
    with TestClient(app) as client:
        sign_in(client)
        created = client.post("/api/tasks", json={"title": "בדיקת תדירות"})
        task_id = created.json()["id"]

        response = client.patch(
            f"/api/tasks/{task_id}", json={"frequency": "monthly"}
        )

        assert response.status_code == 422


def test_edit_controls_are_served() -> None:
    with TestClient(app) as client:
        page = client.get("/")
        script = client.get("/static/app.js")

        assert page.status_code == 200
        assert 'id="form-title"' in page.text
        assert 'id="cancel-edit"' in page.text
        assert script.status_code == 200
        assert 'data-action="edit"' in script.text
        assert 'method: "PATCH"' in script.text
        assert "messageElement.textContent = error.message" in script.text


def test_shared_api_requires_session_and_allows_access_across_users() -> None:
    from app.api.auth import COOKIE_NAME

    with TestClient(app) as owner, TestClient(app) as other:
        sign_in(owner, "owner@example.com")
        user_id = owner.get("/api/auth/me").json()["id"]
        task_id = owner.post("/api/tasks", json={"title": "Shared", "assignee_id": user_id}).json()["id"]
        operations = [
            ("GET", "/api/tasks", {}, 200),
            ("GET", "/api/users", {}, 200),
            ("POST", "/api/tasks", {"json": {"title": "New"}}, 201),
            ("PATCH", f"/api/tasks/{task_id}", {"json": {"title": "Edited"}}, 200),
            ("DELETE", f"/api/tasks/{task_id}", {}, 204),
        ]
        for method, path, kwargs, _ in operations:
            assert other.request(method, path, **kwargs).status_code == 401

        sign_in(other, "other@example.com")
        for method, path, kwargs, expected in operations:
            response = other.request(method, path, **kwargs)
            assert response.status_code == expected
            if method == "PATCH":
                assert response.json()["assignee_id"] == user_id
            if path == "/api/users":
                assert len(response.json()) == 2
                assert all(set(user) == {"id", "name"} for user in response.json())
            if method == "GET" and path == "/api/tasks":
                assert any(task["id"] == task_id for task in response.json())

        token = other.cookies[COOKIE_NAME]
        assert other.post("/api/auth/logout").status_code == 204
        for method, path, kwargs, _ in operations:
            response = other.request(method, path, headers={"Cookie": f"{COOKIE_NAME}={token}"}, **kwargs)
            assert response.status_code == 401


def test_assignment_can_be_changed_and_cleared() -> None:
    from app.database import connection

    with TestClient(app) as client, TestClient(app) as other:
        sign_in(client)
        sign_in(other, "other@example.com")
        first = client.get("/api/auth/me").json()["id"]
        second = other.get("/api/auth/me").json()["id"]
        rows = client.get("/api/tasks").json()
        assert rows and all(task["assignee"] is None for task in rows)
        created = client.post("/api/tasks", json={"title": "Unassigned"}).json()
        assert created["assignee_id"] is None
        path = f"/api/tasks/{created['id']}"
        for user_id in (first, second, None):
            result = client.patch(path, json={"assignee_id": user_id})
            assert result.status_code == 200
            assert result.json()["assignee_id"] == user_id
        assert client.patch(path, json={"assignee_id": 999999}).status_code == 422
        with connection() as db:
            db.execute("UPDATE users SET disabled_at = CURRENT_TIMESTAMP WHERE id = ?", (second,))
        assert client.post("/api/tasks", json={"title": "Invalid", "assignee_id": second}).status_code == 422

