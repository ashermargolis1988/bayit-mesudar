import os
import socket
from threading import Event, Thread
from time import monotonic

import httpx
import pytest
import uvicorn

from app.main import create_app


@pytest.fixture
def site_url(request):
    external_url = request.config.getoption("--base-url") or os.getenv("BAYIT_E2E_BASE_URL")
    if external_url:
        yield external_url.rstrip("/")
        return

    # Bind before starting Uvicorn so another process cannot take the assigned port.
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(create_app(), log_level="warning"))
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = monotonic() + 15
            pause = Event()
            with httpx.Client(timeout=0.5, trust_env=False) as client:
                while monotonic() < deadline and thread.is_alive():
                    try:
                        if client.get(f"{url}/health/ready").status_code == 200:
                            break
                    except httpx.RequestError:
                        pass
                    pause.wait(0.05)
                else:
                    pytest.fail("The isolated Uvicorn server did not become ready")
            yield url
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            if thread.is_alive():
                pytest.fail("The isolated Uvicorn server did not stop")
