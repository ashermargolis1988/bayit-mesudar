from collections.abc import Iterator
from tempfile import TemporaryDirectory
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import database


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch) -> Iterator[None]:
    with TemporaryDirectory(dir=tmp_path) as directory:
        monkeypatch.setattr(database, "DB_PATH", Path(directory) / "test.db")
        yield


@pytest.fixture
def app():
    from app.main import create_app

    return create_app()


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def credentials():
    def build(email="user@example.com"):
        return {"email": email, "password": "a long test password"}

    return build


@pytest.fixture
def sign_in(credentials):
    def register(client, email="user@example.com"):
        response = client.post(
            "/api/auth/register", json={**credentials(email), "name": "Test"}
        )
        assert response.status_code == 201, response.text
        return response.json()

    return register
