"""Exercise the HTTP entry points of a fresh, disposable deployment."""

import json
import sys
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener
from uuid import uuid4


def smoke(base_url):
    client = build_opener(HTTPCookieProcessor(CookieJar()))

    def request(path, expected, *, method="GET", payload=None):
        body = json.dumps(payload).encode() if payload is not None else None
        message = Request(
            base_url + path, data=body, headers={"Content-Type": "application/json"}, method=method
        )
        try:
            response = client.open(message, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            assert response.status == expected, f"{method} {path}: HTTP {response.status}"
            return response.read()

    assert json.loads(request("/health/live", 200)) == {"status": "ok"}
    assert json.loads(request("/health/ready", 200)) == {"status": "ok"}
    assert b'dir="rtl"' in request("/", 200)
    request("/static/app.js", 200)
    request("/api/tasks", 401)
    account = {
        "name": "Container smoke",
        "email": f"smoke-{uuid4().hex}@example.com",
        "password": "disposable test password",
    }
    request("/api/auth/register", 201, method="POST", payload=account)
    created = json.loads(request("/api/tasks", 201, method="POST", payload={"title": "Container smoke"}))
    assert any(task["id"] == created["id"] for task in json.loads(request("/api/tasks", 200)))
    request(f"/api/tasks/{created['id']}", 204, method="DELETE")
    request("/api/auth/logout", 204, method="POST")
    request("/api/tasks", 401)


if __name__ == "__main__":
    smoke(sys.argv[1].rstrip("/"))
