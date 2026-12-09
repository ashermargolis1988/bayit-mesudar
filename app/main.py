from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api.auth import router as auth_router
from .api.tasks import router as tasks_router
from .api.users import router as users_router
from .database import init_db


ROOT = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="הבית המסודר API",
        description="גרסת לימוד מקומית ב-Python, FastAPI ו-SQLite",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
    app.include_router(tasks_router)
    app.include_router(auth_router)
    app.include_router(users_router)
    app.add_api_route("/", home, include_in_schema=False)
    app.add_api_route("/health", health)
    return app


def home() -> FileResponse:
    return FileResponse(ROOT / "static" / "index.html")


def health() -> dict[str, str]:
    return {"status": "ok"}


app = create_app()

