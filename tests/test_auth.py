from fastapi.testclient import TestClient

from app.api.auth import COOKIE_NAME
from app.main import app
from app.services import auth


def test_auth_session_lifecycle() -> None:
    credentials = {"email": "User@example.com", "password": "a long test password"}
    with TestClient(app) as client:
        assert client.get("/api/auth/me").status_code == 401
        response = client.post("/api/auth/register", json={**credentials, "name": "Test"})
        assert response.status_code == 201
        assert "HttpOnly" in response.headers["set-cookie"]
        assert "SameSite=lax" in response.headers["set-cookie"]
        token = client.cookies[COOKIE_NAME]
        assert token not in response.text
        assert "password_hash" not in response.json()
        assert client.get("/api/auth/me").json() == response.json()
        assert client.post("/api/auth/logout").status_code == 204
        assert client.get("/api/auth/me").status_code == 401
        client.cookies.set(COOKIE_NAME, token)
        assert client.get("/api/auth/me").status_code == 401
        client.cookies.clear()
        assert client.post("/api/auth/login", json=credentials).status_code == 200
        assert client.get("/api/auth/me").status_code == 200
        assert client.post("/api/auth/register", json={**credentials, "name": "Other"}).status_code == 409


def test_auth_errors_do_not_echo_credentials() -> None:
    with TestClient(app) as client:
        response = client.post("/api/auth/register", json={"password": "short-secret"})
        assert response.status_code == 422
        assert "short-secret" not in response.text
        wrong = client.post("/api/auth/login", json={"email": "missing@example.com", "password": "wrong"})
        assert wrong.status_code == 401


def test_expired_and_forged_sessions_are_rejected(monkeypatch) -> None:
    monkeypatch.setattr(auth, "time", lambda: 100)
    with TestClient(app, base_url="https://testserver") as client:
        result = client.post("/api/auth/register", json={
            "email": "user@example.com", "password": "a long test password", "name": "Test",
        })
        assert result.status_code == 201
        assert "Secure" in result.headers["set-cookie"]
        token = client.cookies[COOKIE_NAME]
        with TestClient(app, base_url="https://testserver") as other:
            assert other.get("/api/auth/me", headers={"Cookie": f"{COOKIE_NAME}=fake"}).status_code == 401
            assert other.post("/api/auth/login", json={
                "email": "user@example.com", "password": "wrong",
            }).json() == other.post("/api/auth/login", json={
                "email": "missing@example.com", "password": "wrong",
            }).json()
            logged_in = other.post("/api/auth/login", json={
                "email": "user@example.com", "password": "a long test password",
            })
            assert logged_in.status_code == 200
            assert other.cookies[COOKIE_NAME] != token
        monkeypatch.setattr(auth, "time", lambda: 100 + auth.SESSION_SECONDS)
        assert client.get("/api/auth/me").status_code == 401
