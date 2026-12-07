"""Точка входа FastAPI. Запуск: uvicorn app.main:app --reload"""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import explain, graphs, study
from app.config import PROJECT_ROOT, load_settings
from app.demo import seed_if_empty
from app.dependencies import get_attempt_repository, get_graph_repository
from app.repositories.json_repo import StorageError
from app.services.errors import AppError

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    """При первом запуске (пустая папка data/graphs) создаём два демо-графа."""
    if load_settings().seed_demo:
        seed_if_empty(PROJECT_ROOT / "data" / "demo", get_graph_repository(), get_attempt_repository())
    yield


def create_app() -> FastAPI:
    app = FastAPI(lifespan=lifespan, title="Concept Map & Gap Checker",
                  description="Concept map and knowledge-gap finder", version="1.0.0")

    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError):
        return JSONResponse({"detail": exc.message, **exc.extra}, status_code=exc.status_code)

    @app.exception_handler(StorageError)
    async def storage_error(_: Request, exc: StorageError):
        return JSONResponse({"detail": str(exc)}, status_code=400)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        # Короткий понятный текст вместо длинного списка ошибок Pydantic
        parts = []
        for e in exc.errors():
            loc = ".".join(str(x) for x in e["loc"] if x not in ("body", "query", "path"))
            msg = str(e["msg"]).removeprefix("Value error, ")
            parts.append(f"{loc}: {msg}" if loc else msg)
        return JSONResponse({"detail": "Invalid data: " + "; ".join(parts)}, status_code=422)

    app.include_router(graphs.router, prefix="/api")
    app.include_router(study.router, prefix="/api")
    app.include_router(explain.router, prefix="/api")

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

        @app.get("/", include_in_schema=False)
        def index():
            return FileResponse(STATIC_DIR / "index.html")

    return app


app = create_app()
