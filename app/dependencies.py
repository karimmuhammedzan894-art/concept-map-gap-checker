"""Единственное место, где выбирается реализация хранилища.

Чтобы подключить PostgreSQL, нужно добавить ветку "sql" в _build_repositories
(см. README, раздел «Как подключить PostgreSQL»). Остальной код не меняется.
"""
from __future__ import annotations

from functools import lru_cache

from app.config import load_settings
from app.repositories.base import AttemptRepository, GraphRepository
from app.repositories.json_repo import JsonAttemptRepository, JsonGraphRepository


@lru_cache(maxsize=1)
def _build_repositories() -> tuple[GraphRepository, AttemptRepository]:
    settings = load_settings()
    if settings.storage_backend == "json":
        return (JsonGraphRepository(settings.data_dir),
                JsonAttemptRepository(settings.data_dir))
    # elif settings.storage_backend == "sql":
    #     return SqlGraphRepository(...), SqlAttemptRepository(...)
    raise RuntimeError(f"Unknown STORAGE_BACKEND: {settings.storage_backend!r}")


def get_graph_repository() -> GraphRepository:
    return _build_repositories()[0]


def get_attempt_repository() -> AttemptRepository:
    return _build_repositories()[1]


# ---------- сервисы для FastAPI (Depends) ----------
from app.services.graph_service import GraphService  # noqa: E402
from app.services.study_service import StudyService  # noqa: E402


def get_graph_service() -> GraphService:
    return GraphService(get_graph_repository(), get_attempt_repository())


def get_study_service() -> StudyService:
    return StudyService(get_graph_repository(), get_attempt_repository())


# ---------- Explain: выбор режима local / llm (единственное место) ----------
from app.services.explainer import Explainer, LlmExplainer, LocalExplainer  # noqa: E402


def get_explainer() -> Explainer:
    settings = load_settings()
    local = LocalExplainer(get_graph_repository(), get_attempt_repository())
    if settings.explainer == "llm":
        return LlmExplainer(local, get_graph_repository(), api_key=settings.anthropic_api_key,
                            model=settings.explain_model, cache_dir=settings.data_dir / "explanations")
    return local
