import pytest

from app import dependencies
from app.repositories.json_repo import JsonAttemptRepository, JsonGraphRepository


def test_json_backend_selected(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("STORAGE_BACKEND", "json")
    dependencies._build_repositories.cache_clear()
    assert isinstance(dependencies.get_graph_repository(), JsonGraphRepository)
    assert isinstance(dependencies.get_attempt_repository(), JsonAttemptRepository)
    dependencies._build_repositories.cache_clear()


def test_unknown_backend(monkeypatch):
    monkeypatch.setenv("STORAGE_BACKEND", "mongo")
    dependencies._build_repositories.cache_clear()
    with pytest.raises(RuntimeError):
        dependencies.get_graph_repository()
    dependencies._build_repositories.cache_clear()
