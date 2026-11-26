"""JSON-реализация репозиториев. Всё хранится в data/:

  data/graphs/<graph_id>.json     — один граф = один файл
  data/attempts/<graph_id>.json   — список попыток по графу
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
from pathlib import Path

from app.models import Attempt, ConceptGraph

_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class StorageError(Exception):
    """Ошибка хранилища (битый файл, недопустимый id и т.п.)."""


def _check_id(value: str) -> str:
    # Защита от выхода за пределы папки данных ("../../etc/passwd")
    if not _SAFE_ID.match(value):
        raise StorageError(f"Недопустимый идентификатор: {value!r}")
    return value


def atomic_write_text(path: Path, text: str) -> None:
    """Атомарная запись: пишем во временный файл рядом, затем os.replace.
    Если программа упадёт посреди записи, старый файл останется целым."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)  # атомарно и на Windows, и на Unix
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise StorageError(f"Файл {path.name} повреждён: {e}") from e


class JsonGraphRepository:
    def __init__(self, data_dir: Path) -> None:
        self._dir = Path(data_dir) / "graphs"
        self._lock = threading.RLock()

    def _path(self, graph_id: str) -> Path:
        return self._dir / f"{_check_id(graph_id)}.json"

    def get(self, graph_id: str) -> ConceptGraph | None:
        path = self._path(graph_id)
        with self._lock:
            if not path.exists():
                return None
            return ConceptGraph.model_validate(_read_json(path))

    def list(self) -> list[ConceptGraph]:
        with self._lock:
            if not self._dir.exists():
                return []
            graphs = [ConceptGraph.model_validate(_read_json(p))
                      for p in sorted(self._dir.glob("*.json"))]
        graphs.sort(key=lambda g: g.created_at, reverse=True)
        return graphs

    def save(self, graph: ConceptGraph) -> None:
        with self._lock:
            atomic_write_text(self._path(graph.id), graph.model_dump_json(indent=2))

    def delete(self, graph_id: str) -> bool:
        path = self._path(graph_id)
        with self._lock:
            if not path.exists():
                return False
            path.unlink()
            return True


class JsonAttemptRepository:
    def __init__(self, data_dir: Path) -> None:
        self._dir = Path(data_dir) / "attempts"
        self._lock = threading.RLock()

    def _path(self, graph_id: str) -> Path:
        return self._dir / f"{_check_id(graph_id)}.json"

    def _load(self, graph_id: str) -> list[Attempt]:
        path = self._path(graph_id)
        if not path.exists():
            return []
        return [Attempt.model_validate(a) for a in _read_json(path)]

    def _dump(self, graph_id: str, attempts: list[Attempt]) -> None:
        payload = [a.model_dump(mode="json") for a in attempts]
        atomic_write_text(self._path(graph_id), json.dumps(payload, ensure_ascii=False, indent=2))

    def get(self, attempt_id: str) -> Attempt | None:
        with self._lock:
            if not self._dir.exists():
                return None
            for path in self._dir.glob("*.json"):
                for a in self._load(path.stem):
                    if a.id == attempt_id:
                        return a
        return None

    def save(self, attempt: Attempt) -> None:
        with self._lock:
            attempts = self._load(attempt.graph_id)
            for i, existing in enumerate(attempts):
                if existing.id == attempt.id:
                    attempts[i] = attempt
                    break
            else:
                attempts.append(attempt)
            self._dump(attempt.graph_id, attempts)

    def list_attempts_by_graph(self, graph_id: str) -> list[Attempt]:
        with self._lock:
            attempts = self._load(graph_id)
        attempts.sort(key=lambda a: a.timestamp)
        return attempts

    def delete_by_graph(self, graph_id: str) -> int:
        path = self._path(graph_id)
        with self._lock:
            count = len(self._load(graph_id))
            if path.exists():
                path.unlink()
            return count
